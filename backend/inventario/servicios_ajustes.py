from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from .aprobaciones import SolicitudAjusteStock
from .implementos_models import StockImplemento, MovimientoImplemento
from .servicio_auditoria import registrar_evento


def exigir_permiso(usuario, permiso):
    if (
        not usuario
        or not usuario.is_authenticated
        or not usuario.is_active
        or not usuario.has_perm(permiso)
    ):
        raise PermissionDenied("No tienes permiso para esta operacion.")


def validar_cantidad(cantidad):
    if type(cantidad) is not int or cantidad < 0:
        raise ValidationError("La cantidad debe ser un entero no negativo.")


def validar_motivo(motivo):
    if not isinstance(motivo, str) or not motivo.strip():
        raise ValidationError("Debes indicar el motivo.")
    return motivo.strip()


def registrar_diferencia(stock, nueva_cantidad, usuario, motivo):
    diferencia = nueva_cantidad - stock.cantidad

    if diferencia == 0:
        raise ValidationError("La cantidad no ha cambiado.")

    tipo = (
        MovimientoImplemento.ENTRADA
        if diferencia > 0
        else MovimientoImplemento.SALIDA
    )

    movimiento = MovimientoImplemento.objects.create(
        stock=stock,
        tipo=tipo,
        cantidad=abs(diferencia),
        usuario=usuario,
        detalle=motivo[:250],
    )

    stock.refresh_from_db(fields=["cantidad"])

    if stock.cantidad != nueva_cantidad:
        raise ValidationError("No coincide el stock actualizado.")

    return movimiento


@transaction.atomic
def ajustar_stock_directo(*, usuario, stock_id, cantidad, motivo):
    exigir_permiso(usuario, "inventario.aprobar_ajuste_stock")
    validar_cantidad(cantidad)
    motivo = validar_motivo(motivo)

    stock = StockImplemento.objects.select_for_update().get(
        pk=stock_id
    )

    registrar_diferencia(
        stock, cantidad, usuario, "Ajuste directo: " + motivo
    )

    # MovimientoImplemento registra automaticamente
    # el valor anterior, nuevo, usuario y motivo.
    return stock


@transaction.atomic
def solicitar_ajuste(*, usuario, stock_id, cantidad, motivo):
    exigir_permiso(usuario, "inventario.add_solicitudajustestock")
    validar_cantidad(cantidad)
    motivo = validar_motivo(motivo)

    stock = StockImplemento.objects.select_for_update().get(
        pk=stock_id
    )

    if stock.cantidad == cantidad:
        raise ValidationError("La cantidad solicitada es igual al stock.")

    if SolicitudAjusteStock.objects.filter(
        stock=stock,
        estado="pendiente",
    ).exists():
        raise ValidationError(
            "Ya existe una solicitud pendiente para este stock."
        )

    solicitud = SolicitudAjusteStock.objects.create(
        stock=stock,
        cantidad_anterior=stock.cantidad,
        cantidad_solicitada=cantidad,
        motivo=motivo,
        solicitado_por=usuario,
    )

    registrar_evento(
        usuario=usuario,
        accion="APROBACION",
        entidad="SolicitudAjusteStock",
        objeto_id=solicitud.pk,
        anterior={"cantidad": stock.cantidad},
        nuevo={
            "cantidad_solicitada": cantidad,
            "estado": "pendiente",
        },
        motivo=motivo,
        sede=stock.sede.name,
    )

    # Aqui NO se modifica el stock.
    return solicitud


@transaction.atomic
def resolver_ajuste(*, usuario, solicitud_id, decision, observacion):
    exigir_permiso(usuario, "inventario.aprobar_ajuste_stock")
    observacion = validar_motivo(observacion)

    if decision not in ("aprobada", "rechazada"):
        raise ValidationError("Decision no permitida.")

    solicitud = SolicitudAjusteStock.objects.select_for_update().get(
        pk=solicitud_id
    )

    if solicitud.estado != "pendiente":
        raise ValidationError("La solicitud ya fue revisada.")

    if solicitud.solicitado_por_id == usuario.pk:
        raise ValidationError(
            "No puedes aprobar ni revisar tu propia solicitud."
        )

    stock = StockImplemento.objects.select_for_update().get(
        pk=solicitud.stock_id
    )

    if decision == "aprobada":
        if stock.cantidad != solicitud.cantidad_anterior:
            raise ValidationError(
                "El stock cambio desde la solicitud. "
                "Debe revisarse nuevamente."
            )

        registrar_diferencia(
            stock,
            solicitud.cantidad_solicitada,
            usuario,
            f"Ajuste aprobado #{solicitud.pk}: "
            f"{solicitud.motivo}. {observacion}",
        )

    solicitud.estado = decision
    solicitud.aprobado_por = usuario
    solicitud.observacion_revision = observacion
    solicitud.revisado_at = timezone.now()
    solicitud.save(update_fields=[
        "estado", "aprobado_por",
        "observacion_revision", "revisado_at",
    ])

    registrar_evento(
        usuario=usuario,
        accion="APROBACION",
        entidad="SolicitudAjusteStock",
        objeto_id=solicitud.pk,
        anterior={
            "estado": "pendiente",
            "cantidad": solicitud.cantidad_anterior,
        },
        nuevo={
            "estado": decision,
            "cantidad": stock.cantidad,
            "solicitante_id": solicitud.solicitado_por_id,
        },
        motivo=observacion,
        sede=stock.sede.name,
    )

    return solicitud