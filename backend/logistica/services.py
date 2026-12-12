"""Todas las transiciones logísticas se realizan en transacciones bloqueadas.

No se confunde la constancia revisada por Morgillo con una consulta directa
al estado oficial de SUNAT: la integración SUNAT no forma parte de esta fase.
"""
from datetime import date
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from content.models import Branch
from inventario.models import UnidadMaquinaria, StockImplemento, MovimientoImplemento, MovimientoMaquinaria
from .models import Traslado, LineaTraslado, DocumentoTraslado, EventoTraslado


ADMIN_ROL = "Administrador_App"


def puede_administrar(user):
    return (user and user.is_authenticated and user.is_active and
            (user.is_superuser or (user.is_staff and
             user.groups.filter(name=ADMIN_ROL).exists())))


def exigir(user, permiso):
    if not puede_administrar(user) or not user.has_perm("logistica." + permiso):
        raise PermissionDenied("No autorizado para esta operacion logistica.")


def visible_para(user):
    consulta = Traslado.objects.all()
    if not user or not user.is_authenticated or not user.is_active:
        return consulta.none()
    if puede_administrar(user):
        return consulta
    if (not user.groups.filter(name="Vendedor").exists()
            or not user.has_perm("logistica.view_traslado")):
        return consulta.none()
    perfil = getattr(user, "perfil_morgillo", None)
    sede_id = getattr(perfil, "sede_id", None)
    if not sede_id:
        return consulta.none()
    from django.db.models import Q
    return consulta.filter(Q(sede_origen_id=sede_id) | Q(sede_destino_id=sede_id))


def evento(traslado, usuario, accion, descripcion=""):
    EventoTraslado.objects.create(
        traslado=traslado, usuario=usuario, accion=accion,
        estado=traslado.estado, descripcion=descripcion[:2000],
    )


def _bloquear(pk):
    return Traslado.objects.select_for_update().get(pk=pk)


def _validar_lineas(traslado):
    lineas = list(traslado.lineas.select_related("unidad", "stock_origen").order_by("pk"))
    if not lineas:
        raise ValidationError("Debes indicar al menos un equipo o implemento.")
    for linea in lineas:
        linea.full_clean()
    return lineas


def _comprobar_disponibilidad(traslado):
    lineas = _validar_lineas(traslado)
    if traslado.retorno_de_id:
        padre = Traslado.objects.select_for_update().get(pk=traslado.retorno_de_id)
        if padre.estado != Traslado.Estado.RECIBIDO or padre.destino_tipo == Traslado.Destino.SEDE:
            raise ValidationError("La custodia externa original no esta confirmada.")
        return lineas
    for linea in lineas:
        if linea.unidad_id:
            unidad = UnidadMaquinaria.objects.select_for_update().get(pk=linea.unidad_id)
            if unidad.sede_id != traslado.sede_origen_id:
                raise ValidationError(f"Maquinaria {unidad.pk} ya no esta en la sede origen.")
            if unidad.estado != UnidadMaquinaria.Estado.DISPONIBLE:
                raise ValidationError(f"Maquinaria {unidad.pk} no esta disponible para traslado.")
            if LineaTraslado.objects.filter(
                unidad_id=unidad.pk,
                traslado__estado__in=[Traslado.Estado.APROBADO, Traslado.Estado.TRANSITO,
                                      Traslado.Estado.INCIDENCIA],
            ).exclude(traslado_id=traslado.pk).exists():
                raise ValidationError(f"Maquinaria {unidad.pk} ya tiene traslado activo.")
            if LineaTraslado.objects.filter(
                unidad_id=unidad.pk, traslado__estado=Traslado.Estado.RECIBIDO,
            ).exclude(traslado__destino_tipo=Traslado.Destino.SEDE).filter(
                traslado__retorno_de__isnull=True,
            ).exclude(traslado__traslado_retorno__estado=Traslado.Estado.RECIBIDO).exists():
                raise ValidationError("Maquinaria en custodia externa: crea su retorno.")
        else:
            stock = StockImplemento.objects.select_for_update().get(pk=linea.stock_origen_id)
            if stock.sede_id != traslado.sede_origen_id:
                raise ValidationError("Stock de implemento distinto de sede origen.")
            if stock.cantidad < linea.cantidad:
                raise ValidationError(f"Stock insuficiente de {stock.producto}.")
    return lineas


@transaction.atomic
def crear(*, usuario, datos):
    exigir(usuario, "add_traslado")
    clave = str(datos.get("clave_solicitud", "")).strip()
    if not clave or len(clave) > 100:
        raise ValidationError("Indica clave_solicitud estable para evitar duplicados.")
    anterior = Traslado.objects.filter(solicitante=usuario, clave_solicitud=clave).first()
    if anterior:
        return anterior, False
    origen = Branch.objects.get(pk=int(datos["sede_origen_id"]))
    destino_tipo = datos.get("destino_tipo", "sede")
    destino = None
    if destino_tipo == Traslado.Destino.SEDE:
        destino = Branch.objects.get(pk=int(datos["sede_destino_id"]))
    retorno_fecha = datos.get("retorno_previsto")
    if retorno_fecha:
        retorno_fecha = date.fromisoformat(str(retorno_fecha))
    traslado = Traslado(
        sede_origen=origen, destino_tipo=destino_tipo, sede_destino=destino,
        retorno_previsto=retorno_fecha,
        destino_nombre=str(datos.get("destino_nombre", "")).strip(),
        destino_direccion=str(datos.get("destino_direccion", "")).strip(),
        evento_nombre=str(datos.get("evento_nombre", "")).strip(),
        responsable_destino=str(datos.get("responsable_destino", "")).strip(),
        observaciones=str(datos.get("observaciones", "")).strip(),
        solicitante=usuario, clave_solicitud=clave,
    )
    traslado.full_clean()
    traslado.save()
    traslado.codigo = f"TR-{timezone.localdate().year}-{traslado.pk:06d}"
    traslado.save(update_fields=["codigo"])
    lineas = datos.get("lineas", [])
    if not isinstance(lineas, list) or not lineas:
        raise ValidationError("Debes incluir lineas de maquinaria o implementos.")
    for dato in lineas:
        if not isinstance(dato, dict):
            raise ValidationError("Linea invalida.")
        unidad_id = dato.get("unidad_id")
        stock_id = dato.get("stock_id")
        cantidad = dato.get("cantidad", 1)
        if bool(unidad_id) == bool(stock_id):
            raise ValidationError("Cada linea requiere unidad_id O stock_id.")
        if isinstance(cantidad, bool) or int(cantidad) < 1:
            raise ValidationError("Cantidad invalida.")
        linea = LineaTraslado(
            traslado=traslado,
            unidad=UnidadMaquinaria.objects.get(pk=int(unidad_id)) if unidad_id else None,
            stock_origen=StockImplemento.objects.get(pk=int(stock_id)) if stock_id else None,
            cantidad=int(cantidad),
        )
        linea.full_clean()
        if linea.unidad_id and linea.unidad.sede_id != origen.pk:
            raise ValidationError("Maquinaria fuera de sede de origen.")
        if linea.stock_origen_id and linea.stock_origen.sede_id != origen.pk:
            raise ValidationError("Implemento fuera de sede de origen.")
        linea.save()
    evento(traslado, usuario, "solicitud", "Solicitud registrada sin afectar el stock.")
    return traslado, True


@transaction.atomic
def aprobar(*, usuario, pk):
    exigir(usuario, "aprobar_traslado")
    t = _bloquear(pk)
    if t.estado != Traslado.Estado.SOLICITADO:
        raise ValidationError("Solo se aprueban solicitudes pendientes.")
    _comprobar_disponibilidad(t)
    t.estado = Traslado.Estado.APROBADO
    t.aprobador = usuario
    t.aprobado_en = timezone.now()
    t.save(update_fields=["estado", "aprobador", "aprobado_en"])
    evento(t, usuario, "aprobacion")
    return t


@transaction.atomic
def registrar_guia(*, usuario, pk, datos):
    exigir(usuario, "change_traslado")
    t = _bloquear(pk)
    if t.estado not in [Traslado.Estado.SOLICITADO, Traslado.Estado.APROBADO]:
        raise ValidationError("La guia no puede modificarse una vez despachado.")
    nueva_serie = str(datos.get("guia_serie", ""))[:20].strip().upper()
    nuevo_numero = str(datos.get("guia_numero", ""))[:30].strip()
    if t.documentos.exists() and (nueva_serie != t.guia_serie or nuevo_numero != t.guia_numero):
        raise ValidationError("Hay documentos adjuntos: no puedes sustituir la guia vinculada.")
    t.guia_tipo = str(datos.get("guia_tipo", "GRE Remitente"))[:30].strip()
    t.guia_serie = str(datos.get("guia_serie", ""))[:20].strip().upper()
    t.guia_numero = str(datos.get("guia_numero", ""))[:30].strip()
    t.guia_ruc = str(datos.get("guia_ruc", ""))[:11].strip()
    if not (t.guia_serie and t.guia_numero and len(t.guia_ruc) == 11 and t.guia_ruc.isdigit()):
        raise ValidationError("Indica serie, numero y RUC de 11 digitos.")
    t.guia_estado = Traslado.GuiaEstado.REGISTRADA
    t.guia_verificada_por = None
    t.guia_verificada_en = None
    t.save(update_fields=["guia_tipo", "guia_serie", "guia_numero", "guia_ruc",
                          "guia_estado", "guia_verificada_por", "guia_verificada_en"])
    evento(t, usuario, "guia_registrada", f"{t.guia_serie}-{t.guia_numero}")
    return t


@transaction.atomic
def verificar_guia(*, usuario, pk, confirmo_aceptacion=False, fuente=""):
    exigir(usuario, "verificar_guia_traslado")
    t = _bloquear(pk)
    if not (confirmo_aceptacion is True and fuente in ("sistema_facturacion", "consulta_sunat")):
        raise ValidationError("Declara expresamente que verificaste aceptacion en facturacion o SUNAT.")
    if t.estado != Traslado.Estado.APROBADO:
        raise ValidationError("Debes aprobar el traslado antes de validar guia.")
    if t.guia_estado != Traslado.GuiaEstado.REGISTRADA:
        raise ValidationError("Registra la guia de remision primero.")
    if t.solicitante_id == usuario.pk and not usuario.is_superuser:
        raise ValidationError("La guia debe verificarla otro responsable autorizado.")
    tipos = set(t.documentos.values_list("tipo", flat=True))
    if DocumentoTraslado.Tipo.CDR not in tipos:
        raise ValidationError("Adjunta CDR o constancia de aceptacion de SUNAT.")
    if not ({DocumentoTraslado.Tipo.GRE_PDF, DocumentoTraslado.Tipo.GRE_XML} & tipos):
        raise ValidationError("Adjunta la guia PDF o XML.")
    t.guia_estado = Traslado.GuiaEstado.VERIFICADA
    t.guia_verificada_en = timezone.now()
    t.guia_verificada_por = usuario
    t.save(update_fields=["guia_estado", "guia_verificada_en", "guia_verificada_por"])
    evento(t, usuario, "sunat_cdr_verificada", f"CDR comprobado por {usuario.pk} via {fuente}; no consulta SUNAT automatica.")
    return t


@transaction.atomic
def despachar(*, usuario, pk, transportista, placa):
    exigir(usuario, "despachar_traslado")
    t = _bloquear(pk)
    if t.estado != Traslado.Estado.APROBADO:
        raise ValidationError("El traslado no esta aprobado o ya fue despachado.")
    if t.guia_estado != Traslado.GuiaEstado.VERIFICADA:
        raise ValidationError("No se puede despachar sin guia aceptada y CDR verificado.")
    transportista = str(transportista).strip()[:180]
    placa = str(placa).strip()[:25].upper()
    if not transportista:
        raise ValidationError("Indica responsable del transporte.")
    lineas = _comprobar_disponibilidad(t)
    for linea in lineas:
        if linea.unidad_id:
            unidad = UnidadMaquinaria.objects.select_for_update().get(pk=linea.unidad_id)
            if t.retorno_de_id:
                if unidad.estado not in (UnidadMaquinaria.Estado.EN_FERIA, UnidadMaquinaria.Estado.INACTIVA):
                    raise ValidationError("Maquinaria no esta registrada en custodia externa.")
                linea.estado_anterior = t.retorno_de.lineas.get(unidad_id=unidad.pk).estado_anterior
            else:
                linea.estado_anterior = unidad.estado
            unidad.estado = UnidadMaquinaria.Estado.INACTIVA
            unidad.save(update_fields=["estado"])
            linea.save(update_fields=["estado_anterior"])
        elif not t.retorno_de_id:
            mov = MovimientoImplemento.objects.create(
                stock_id=linea.stock_origen_id,
                tipo=MovimientoImplemento.SALIDA,
                cantidad=linea.cantidad,
                detalle=f"{t.codigo} despacho hacia {t.destino_nombre or t.sede_destino}"[:250],
                usuario=usuario,
            )
            linea.movimiento_salida = mov
            linea.save(update_fields=["movimiento_salida"])
    t.estado = Traslado.Estado.TRANSITO
    t.despachador = usuario
    t.transportista = transportista
    t.placa = placa
    t.salida_en = timezone.now()
    t.save(update_fields=["estado", "despachador", "transportista", "placa", "salida_en"])
    evento(t, usuario, "despacho", f"Transporte: {transportista}, placa: {placa}")
    return t


@transaction.atomic
def recibir(*, usuario, pk, observaciones=""):
    exigir(usuario, "recibir_traslado")
    t = _bloquear(pk)
    if t.estado != Traslado.Estado.TRANSITO:
        raise ValidationError("Solo se pueden recibir traslados en transito.")
    lineas = _validar_lineas(t)
    for linea in lineas:
        if linea.unidad_id:
            unidad = UnidadMaquinaria.objects.select_for_update().get(pk=linea.unidad_id)
            campos = []
            tipo_mov = None
            if t.destino_tipo == Traslado.Destino.SEDE:
                unidad.sede = t.sede_destino
                unidad.estado = linea.estado_anterior or UnidadMaquinaria.Estado.DISPONIBLE
                unidad.feria_actual = ""
                unidad.ubicacion_temporal = ""
                unidad.fecha_retorno_prevista = None
                unidad.estado_antes_feria = ""
                campos = ["sede", "estado", "feria_actual", "ubicacion_temporal",
                          "fecha_retorno_prevista", "estado_antes_feria"]
                tipo_mov = "retorno" if t.retorno_de_id else "traslado"
            elif t.destino_tipo == Traslado.Destino.FERIA:
                unidad.estado_antes_feria = linea.estado_anterior
                unidad.estado = UnidadMaquinaria.Estado.EN_FERIA
                unidad.feria_actual = t.evento_nombre
                unidad.ubicacion_temporal = t.destino_nombre
                unidad.fecha_retorno_prevista = t.retorno_previsto
                campos = ["estado_antes_feria", "estado", "feria_actual",
                          "ubicacion_temporal", "fecha_retorno_prevista"]
                tipo_mov = "feria"
            else:
                unidad.ubicacion_temporal = t.destino_nombre
                campos = ["ubicacion_temporal"]
            unidad.save(update_fields=campos)
            if tipo_mov:
                m = MovimientoMaquinaria.objects.create(
                    unidad=unidad, tipo=tipo_mov,
                    sede_origen=t.sede_origen,
                    sede_destino=t.sede_destino,
                    feria=t.evento_nombre if tipo_mov == "feria" else (t.retorno_de.evento_nombre if t.retorno_de_id else ""),
                    ubicacion=t.retorno_de.destino_nombre if t.retorno_de_id else t.destino_nombre,
                    retorno_previsto=t.retorno_previsto,
                    responsable=t.responsable_destino,
                    observaciones=t.observaciones[:2000],
                    usuario=usuario,
                )
                linea.movimiento_maquinaria = m
                linea.save(update_fields=["movimiento_maquinaria"])
        elif t.destino_tipo == Traslado.Destino.SEDE:
            destino, _ = StockImplemento.objects.get_or_create(
                producto_id=linea.stock_origen.producto_id,
                sede=t.sede_destino,
                defaults={"cantidad": 0, "stock_minimo": 2},
            )
            m = MovimientoImplemento.objects.create(
                stock=destino, tipo=MovimientoImplemento.ENTRADA,
                cantidad=linea.cantidad, usuario=usuario,
                detalle=f"{t.codigo} recepcion de traslado"[:250],
            )
            linea.movimiento_entrada = m
            linea.save(update_fields=["movimiento_entrada"])
    t.estado = Traslado.Estado.RECIBIDO
    t.receptor = usuario
    t.recibido_en = timezone.now()
    t.observaciones = (t.observaciones + "\n" + str(observaciones).strip()).strip()
    t.save(update_fields=["estado", "receptor", "recibido_en", "observaciones"])
    evento(t, usuario, "recepcion", str(observaciones).strip())
    return t


@transaction.atomic
def reportar_incidencia(*, usuario, pk, descripcion):
    exigir(usuario, "recibir_traslado")
    t = _bloquear(pk)
    if t.estado != Traslado.Estado.TRANSITO:
        raise ValidationError("Solo es posible reportar incidencias en transito.")
    if not str(descripcion).strip():
        raise ValidationError("Describe el faltante, dano o discrepancia.")
    t.estado = Traslado.Estado.INCIDENCIA
    t.incidencia = str(descripcion).strip()
    t.save(update_fields=["estado", "incidencia"])
    evento(t, usuario, "incidencia", t.incidencia)
    return t


@transaction.atomic
def resolver_incidencia(*, usuario, pk, observacion):
    exigir(usuario, "aprobar_traslado")
    t = _bloquear(pk)
    if t.estado != Traslado.Estado.INCIDENCIA:
        raise ValidationError("No hay incidencia pendiente.")
    if not str(observacion).strip():
        raise ValidationError("Indica como se resolvio la incidencia.")
    t.estado = Traslado.Estado.TRANSITO
    t.save(update_fields=["estado"])
    evento(t, usuario, "incidencia_resuelta", str(observacion).strip())
    return t


@transaction.atomic
def cancelar(*, usuario, pk):
    exigir(usuario, "aprobar_traslado")
    t = _bloquear(pk)
    if t.estado not in (Traslado.Estado.SOLICITADO, Traslado.Estado.APROBADO):
        raise ValidationError("No se cancela un traslado que ya salio.")
    t.estado = Traslado.Estado.CANCELADO
    t.save(update_fields=["estado"])
    evento(t, usuario, "cancelacion")
    return t


@transaction.atomic
def crear_retorno(*, usuario, pk, sede_destino_id):
    exigir(usuario, "add_traslado")
    padre = _bloquear(pk)
    if padre.estado != Traslado.Estado.RECIBIDO or padre.destino_tipo == Traslado.Destino.SEDE:
        raise ValidationError("Solo retornan equipos recibidos en destino externo.")
    if hasattr(padre, "traslado_retorno"):
        raise ValidationError("Este traslado ya tiene un retorno creado.")
    destino = Branch.objects.get(pk=int(sede_destino_id))
    retorno = Traslado.objects.create(
        retorno_de=padre, sede_origen=None, destino_tipo=Traslado.Destino.SEDE,
        sede_destino=destino, destino_nombre="", destino_direccion="",
        responsable_destino="", solicitante=usuario,
        clave_solicitud=f"retorno-{padre.pk}",
        observaciones=f"Retorno desde {padre.destino_nombre} - {padre.codigo}",
    )
    retorno.full_clean()
    retorno.codigo = f"TR-{timezone.localdate().year}-{retorno.pk:06d}"
    retorno.save(update_fields=["codigo"])
    for original in padre.lineas.all():
        LineaTraslado.objects.create(
            traslado=retorno, unidad_id=original.unidad_id,
            stock_origen_id=original.stock_origen_id,
            cantidad=original.cantidad,
            estado_anterior=original.estado_anterior,
        )
    evento(retorno, usuario, "retorno_solicitado", f"Retorno de {padre.codigo}")
    return retorno
