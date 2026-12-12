from datetime import datetime
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from .cotizaciones import CotizacionApp
from .numeracion import CodigoVendedorApp, CorrelativoProformaApp
from .servicio_auditoria import registrar_evento


@transaction.atomic
def numerar_cotizacion(*, usuario, cotizacion_id):
    if (
        not usuario
        or not usuario.is_authenticated
        or not usuario.is_active
        or not usuario.has_perm("inventario.emitir_cotizacion_app")
    ):
        raise PermissionDenied("No autorizado para emitir proformas.")

    # Bloqueo del vendedor: serializa sus emisiones
    # concurrentes en PostgreSQL.
    get_user_model().objects.select_for_update().get(pk=usuario.pk)

    cotizacion = CotizacionApp.objects.select_for_update().get(
        pk=cotizacion_id
    )

    if cotizacion.vendedor_id != usuario.pk:
        raise PermissionDenied("La cotizacion pertenece a otro vendedor.")

    # Reintentos: nunca asignar un segundo numero.
    if cotizacion.numero:
        return cotizacion

    if cotizacion.estado != "emitida":
        raise ValidationError("La cotizacion no esta lista para emitir.")

    if (
        not isinstance(cotizacion.datos_emision, dict)
        or not cotizacion.datos_emision
        or cotizacion.total <= 0
        or not (cotizacion.html_emitido or cotizacion.pdf_emitido)
    ):
        raise ValidationError(
            "Faltan datos comerciales o documento de emision."
        )

    try:
        asignacion = CodigoVendedorApp.objects.select_for_update().get(
            vendedor=usuario,
            activo=True,
        )
    except CodigoVendedorApp.DoesNotExist:
        raise ValidationError(
            "El vendedor no tiene un codigo activo asignado."
        )

    asignacion.full_clean()
    codigo = asignacion.codigo

    if codigo == "000":
        raise ValidationError("El codigo 000 no esta permitido.")

    zona = cotizacion.zona
    empresa = str(cotizacion.empresa_codigo)

    if zona not in ("S", "C"):
        raise ValidationError("Zona invalida.")

    if empresa not in ("1", "2", "3", "4"):
        raise ValidationError("Empresa facturadora invalida.")

    fecha = datetime.now(ZoneInfo("America/Lima"))
    anio = fecha.year

    contador, _ = CorrelativoProformaApp.objects.select_for_update().get_or_create(
        vendedor=usuario,
        anio=anio,
        defaults={"ultimo": 0},
    )

    siguiente = contador.ultimo + 1

    if siguiente > 9999:
        raise ValidationError(
            "Se alcanzo el limite anual de correlativos."
        )

    numero = (
        f"{codigo}-{anio % 100:02d}-"
        f"{siguiente:04d}-{zona}-{empresa}"
    )

    contador.ultimo = siguiente
    contador.save(update_fields=["ultimo"])

    cotizacion.numero = numero
    cotizacion.codigo_vendedor = codigo
    cotizacion.fecha_emision = fecha
    cotizacion.save(update_fields=[
        "numero",
        "codigo_vendedor",
        "fecha_emision",
    ])

    registrar_evento(
        usuario=usuario,
        accion="COTIZACION",
        entidad="CotizacionApp",
        objeto_id=cotizacion.pk,
        anterior={"numero": None},
        nuevo={
            "numero": numero,
            "vendedor_id": usuario.pk,
            "anio": anio,
            "correlativo": siguiente,
            "zona": zona,
            "empresa": empresa,
        },
        motivo="Numeracion de proforma emitida",
    )

    return cotizacion