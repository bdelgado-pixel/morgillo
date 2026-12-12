from decimal import Decimal, InvalidOperation

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from content.models import Product
from .precios import PrecioApp, SolicitudCambioPrecio
from .servicio_auditoria import registrar_evento


def validar_permiso(usuario, permiso):
    if (
        not usuario
        or not usuario.is_authenticated
        or not usuario.is_active
        or not usuario.has_perm(permiso)
    ):
        raise PermissionDenied("No tienes permiso para esta operacion.")


def validar_datos(moneda, monto, motivo):
    moneda = str(moneda).strip().upper()

    if moneda not in ("USD", "PEN"):
        raise ValidationError("Moneda no permitida.")

    try:
        cantidad = Decimal(str(monto))
        if (
            not cantidad.is_finite()
            or cantidad <= 0
            or cantidad >= Decimal("1000000000000")
            or cantidad != cantidad.quantize(Decimal("0.01"))
        ):
            raise ValidationError("Monto invalido.")
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError("Monto invalido.")

    if not isinstance(motivo, str) or not motivo.strip():
        raise ValidationError("El motivo es obligatorio.")

    return moneda, cantidad, motivo.strip()


@transaction.atomic
def cambiar_precio_directo(
    *, usuario, producto_id, moneda, monto, motivo
):
    validar_permiso(usuario, "inventario.gestionar_precio_app")
    moneda, monto, motivo = validar_datos(moneda, monto, motivo)

    producto = Product.objects.select_for_update().get(pk=producto_id)

    precio = PrecioApp.objects.select_for_update().filter(
        producto=producto
    ).first()

    if precio is None:
        anterior = {}
        precio = PrecioApp(
            producto=producto,
            moneda=moneda,
            monto=monto,
            version=1,
            actualizado_por=usuario,
        )
    else:
        anterior = {
            "moneda": precio.moneda,
            "monto": str(precio.monto),
            "version": precio.version,
        }

        if precio.moneda == moneda and precio.monto == monto:
            raise ValidationError("El precio no ha cambiado.")

        precio.moneda = moneda
        precio.monto = monto
        precio.version += 1
        precio.actualizado_por = usuario

    precio.full_clean()
    precio.save()

    registrar_evento(
        usuario=usuario,
        accion="PRECIO",
        entidad="PrecioApp",
        objeto_id=precio.pk,
        anterior=anterior,
        nuevo={
            "producto_id": producto.pk,
            "moneda": precio.moneda,
            "monto": str(precio.monto),
            "version": precio.version,
        },
        motivo=motivo,
    )

    return precio


@transaction.atomic
def solicitar_cambio_precio(
    *, usuario, producto_id, moneda, monto, motivo
):
    validar_permiso(
        usuario, "inventario.add_solicitudcambioprecio"
    )
    moneda, monto, motivo = validar_datos(moneda, monto, motivo)

    producto = Product.objects.select_for_update().get(pk=producto_id)

    precio = PrecioApp.objects.select_for_update().filter(
        producto=producto
    ).first()

    if precio is None:
        raise ValidationError(
            "El administrador debe establecer el precio inicial."
        )

    if precio.moneda == moneda and precio.monto == monto:
        raise ValidationError("El precio solicitado es el mismo.")

    if SolicitudCambioPrecio.objects.filter(
        producto=producto,
        estado="pendiente",
    ).exists():
        raise ValidationError(
            "Ya existe una solicitud de precio pendiente."
        )

    solicitud = SolicitudCambioPrecio.objects.create(
        producto=producto,
        moneda_anterior=precio.moneda,
        monto_anterior=precio.monto,
        version_anterior=precio.version,
        moneda_nueva=moneda,
        monto_nuevo=monto,
        motivo=motivo,
        solicitado_por=usuario,
    )

    registrar_evento(
        usuario=usuario,
        accion="APROBACION",
        entidad="SolicitudCambioPrecio",
        objeto_id=solicitud.pk,
        anterior={
            "moneda": precio.moneda,
            "monto": str(precio.monto),
            "version": precio.version,
        },
        nuevo={
            "moneda_solicitada": moneda,
            "monto_solicitado": str(monto),
            "estado": "pendiente",
        },
        motivo=motivo,
    )

    return solicitud


@transaction.atomic
def resolver_cambio_precio(
    *, usuario, solicitud_id, decision, observacion
):
    validar_permiso(usuario, "inventario.gestionar_precio_app")

    if decision not in ("aprobada", "rechazada"):
        raise ValidationError("Decision no permitida.")

    if not isinstance(observacion, str) or not observacion.strip():
        raise ValidationError("La observacion es obligatoria.")

    referencia = SolicitudCambioPrecio.objects.get(pk=solicitud_id)

    # Siempre bloquear primero el producto.
    Product.objects.select_for_update().get(
        pk=referencia.producto_id
    )

    solicitud = SolicitudCambioPrecio.objects.select_for_update().get(
        pk=solicitud_id
    )

    if solicitud.estado != "pendiente":
        raise ValidationError("La solicitud ya fue revisada.")

    if solicitud.solicitado_por_id == usuario.pk:
        raise ValidationError(
            "No puedes aprobar tu propia solicitud."
        )

    precio = PrecioApp.objects.select_for_update().get(
        producto_id=solicitud.producto_id
    )

    if decision == "aprobada":
        if (
            precio.version != solicitud.version_anterior
            or precio.moneda != solicitud.moneda_anterior
            or precio.monto != solicitud.monto_anterior
        ):
            raise ValidationError(
                "El precio cambio mientras estaba pendiente. "
                "Debes crear una nueva solicitud."
            )

        cambiar_precio_directo(
            usuario=usuario,
            producto_id=solicitud.producto_id,
            moneda=solicitud.moneda_nueva,
            monto=solicitud.monto_nuevo,
            motivo=(
                f"Solicitud #{solicitud.pk} aprobada: "
                f"{solicitud.motivo}. {observacion}"
            ),
        )

    solicitud.estado = decision
    solicitud.revisado_por = usuario
    solicitud.observacion_revision = observacion.strip()
    solicitud.revisado_en = timezone.now()
    solicitud.save(update_fields=[
        "estado", "revisado_por",
        "observacion_revision", "revisado_en",
    ])

    registrar_evento(
        usuario=usuario,
        accion="APROBACION",
        entidad="SolicitudCambioPrecio",
        objeto_id=solicitud.pk,
        anterior={"estado": "pendiente"},
        nuevo={
            "estado": decision,
            "revisado_por_id": usuario.pk,
        },
        motivo=observacion.strip(),
    )

    return solicitud