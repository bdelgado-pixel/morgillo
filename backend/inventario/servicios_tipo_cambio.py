from decimal import Decimal, InvalidOperation

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from .tipo_cambio import TipoCambioComercialApp
from .servicio_auditoria import registrar_evento


@transaction.atomic
def actualizar_tipo_cambio_comercial(*, usuario, tasa, motivo):
    if (
        not usuario
        or not usuario.is_authenticated
        or not usuario.is_active
        or not usuario.has_perm("inventario.gestionar_precio_app")
    ):
        raise PermissionDenied(
            "No tienes permiso para actualizar el tipo de cambio."
        )

    if isinstance(tasa, bool):
        raise ValidationError("Tipo de cambio invalido.")

    try:
        tasa = Decimal(str(tasa))

        if (
            not tasa.is_finite()
            or tasa < Decimal("0.0001")
            or tasa > Decimal("100.0000")
            or tasa != tasa.quantize(Decimal("0.0001"))
        ):
            raise ValidationError("Tipo de cambio invalido.")

    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError("Tipo de cambio invalido.")

    if not isinstance(motivo, str) or not motivo.strip():
        raise ValidationError("El motivo es obligatorio.")

    motivo = motivo.strip()

    if len(motivo) > 500:
        raise ValidationError("El motivo es demasiado largo.")

    tipo_cambio, creado = (
        TipoCambioComercialApp.objects.select_for_update()
        .get_or_create(
            codigo="USD_PEN",
            defaults={
                "soles_por_dolar": tasa,
                "actualizado_por": usuario,
            },
        )
    )

    if creado:
        anterior = {}
    else:
        anterior = {
            "soles_por_dolar": str(tipo_cambio.soles_por_dolar),
            "version": tipo_cambio.version,
        }

        if tipo_cambio.soles_por_dolar == tasa:
            raise ValidationError(
                "El tipo de cambio no ha cambiado."
            )

        tipo_cambio.soles_por_dolar = tasa
        tipo_cambio.version += 1
        tipo_cambio.actualizado_por = usuario

        tipo_cambio.full_clean()
        tipo_cambio.save(update_fields=[
            "soles_por_dolar",
            "version",
            "actualizado_por",
            "actualizado_en",
        ])

    registrar_evento(
        usuario=usuario,
        accion="PRECIO",
        entidad="TipoCambioComercialApp",
        objeto_id=tipo_cambio.pk,
        anterior=anterior,
        nuevo={
            "codigo": "USD_PEN",
            "soles_por_dolar": str(tipo_cambio.soles_por_dolar),
            "version": tipo_cambio.version,
        },
        motivo=motivo,
    )

    return tipo_cambio