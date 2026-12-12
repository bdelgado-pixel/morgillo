from decimal import Decimal, InvalidOperation

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from content.models import Product
from .precios_zona import PrecioZonaApp
from .servicio_auditoria import registrar_evento


@transaction.atomic
def guardar_precio_zona(
    *,
    usuario,
    producto_id,
    zona,
    moneda,
    monto,
    tax_mode,
    emisor_ref,
    revisado,
    motivo,
):
    if (
        not usuario
        or not usuario.is_authenticated
        or not usuario.is_active
        or not usuario.has_perm("inventario.gestionar_precio_app")
    ):
        raise PermissionDenied("Sin permiso para modificar precios.")

    if zona not in ("S", "C"):
        raise ValidationError("Zona invalida.")

    if moneda not in ("USD", "PEN"):
        raise ValidationError("Moneda invalida.")

    if tax_mode not in ("included", "excluded", "exempt"):
        raise ValidationError("Tratamiento de IGV invalido.")

    if type(revisado) is not bool:
        raise ValidationError("Estado de revision invalido.")

    if not isinstance(emisor_ref, str) or len(emisor_ref) > 80:
        raise ValidationError("Referencia de empresa invalida.")

    emisor_ref = emisor_ref.strip()

    if not isinstance(motivo, str) or not motivo.strip():
        raise ValidationError("El motivo es obligatorio.")

    if monto is not None:
        try:
            if isinstance(monto, bool):
                raise ValueError()

            monto = Decimal(str(monto))

            if (
                not monto.is_finite()
                or monto <= 0
                or monto >= Decimal("1000000000000")
                or monto != monto.quantize(Decimal("0.01"))
            ):
                raise ValueError()

        except (ValueError, InvalidOperation, TypeError):
            raise ValidationError("Monto invalido.")

    if revisado and (monto is None or not emisor_ref):
        raise ValidationError(
            "Para validar el precio se requiere monto y empresa."
        )

    # Bloquear el producto para serializar cambios en PostgreSQL.
    producto = Product.objects.select_for_update().get(
        pk=producto_id
    )

    precio = PrecioZonaApp.objects.select_for_update().filter(
        producto=producto,
        zona=zona,
    ).first()

    anterior = {}

    if precio is None:
        precio = PrecioZonaApp(
            producto=producto,
            zona=zona,
        )
    else:
        anterior = {
            "moneda": precio.moneda,
            "monto": str(precio.monto) if precio.monto is not None else None,
            "tax_mode": precio.tax_mode,
            "emisor_ref": precio.emisor_ref,
            "revisado": precio.revisado,
            "version": precio.version,
        }

        if (
            precio.moneda == moneda
            and precio.monto == monto
            and precio.tax_mode == tax_mode
            and precio.emisor_ref == emisor_ref
            and precio.revisado == revisado
        ):
            raise ValidationError("No hay cambios comerciales.")

        precio.version += 1

    precio.moneda = moneda
    precio.monto = monto
    precio.tax_mode = tax_mode
    precio.emisor_ref = emisor_ref
    precio.revisado = revisado
    precio.actualizado_por = usuario

    precio.full_clean()
    precio.save()

    registrar_evento(
        usuario=usuario,
        accion="PRECIO",
        entidad="PrecioZonaApp",
        objeto_id=precio.pk,
        anterior=anterior,
        nuevo={
            "producto_id": producto.pk,
            "zona": zona,
            "moneda": moneda,
            "monto": str(monto) if monto is not None else None,
            "tax_mode": tax_mode,
            "emisor_ref": emisor_ref,
            "revisado": revisado,
            "version": precio.version,
        },
        motivo=motivo.strip(),
    )

    return precio