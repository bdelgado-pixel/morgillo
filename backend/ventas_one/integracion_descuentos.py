"""Autorizaciones de descuento por linea: solo el backend decide importes."""
from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError

from .models import ClienteComercial, SolicitudDescuento, RegistroAuditoriaComercial

CENTAVO = Decimal('0.01')


def monto_descuento_unitario(precio, porcentaje):
    """Porcentaje autorizado sobre el precio del equipo principal, no accesorios."""
    precio = Decimal(str(precio))
    porcentaje = Decimal(str(porcentaje))
    if not precio.is_finite() or precio <= 0 or not porcentaje.is_finite() or not (Decimal('0') < porcentaje <= Decimal('100')):
        raise ValidationError('Precio o porcentaje de descuento fuera de rango.')
    resultado = (precio * porcentaje / Decimal('100')).quantize(CENTAVO, rounding=ROUND_HALF_UP)
    if resultado <= 0:
        raise ValidationError('El descuento autorizado es inferior a un centavo.')
    return resultado


def validar_descuento_aprobado(*, usuario, datos, cliente_documento, cliente_nombre,
                              solicitud_id, producto_id, version, zona, cantidad, precio_principal):
    """Validacion dentro de transaction.atomic, con filas bloqueadas en PostgreSQL."""
    cliente_id = datos.get('cliente_id')
    if type(cliente_id) is not int or cliente_id < 1:
        raise ValidationError('Para cotizar con descuento, selecciona el cliente del CRM (cliente_id).')
    try:
        cli = ClienteComercial.objects.get(id=cliente_id, vendedor=usuario, archivado=False)
    except ClienteComercial.DoesNotExist as exc:
        raise ValidationError('Cliente CRM no disponible para este vendedor.') from exc
    if cli.nombre.strip().casefold() != cliente_nombre.strip().casefold():
        raise ValidationError('El nombre de la proforma debe coincidir con el cliente CRM autorizado.')
    if cli.documento and cli.documento.strip() != cliente_documento.strip():
        raise ValidationError('El documento de la proforma debe coincidir con el cliente CRM autorizado.')

    try:
        solicitud = SolicitudDescuento.objects.select_for_update().get(pk=solicitud_id)
    except SolicitudDescuento.DoesNotExist as exc:
        raise ValidationError('Solicitud de descuento no encontrada.') from exc

    if solicitud.vendedor_id != usuario.pk or solicitud.cliente_id != cli.pk:
        raise ValidationError('La autorizacion no pertenece al vendedor y cliente de la proforma.')
    if solicitud.producto_id != producto_id or solicitud.version_precio != version or solicitud.zona != zona:
        raise ValidationError('La autorizacion no corresponde a este producto, zona o version de precio.')
    if solicitud.estado != 'aprobado' or not solicitud.resuelto_por_id or not solicitud.resuelto_en:
        raise ValidationError('El descuento requiere aprobacion del administrador.')
    if solicitud.resuelto_por_id == usuario.pk:
        raise ValidationError('Un vendedor no puede aprobar su propio descuento.')
    if solicitud.cotizacion_aplicada_id is not None:
        raise ValidationError('Esta autorizacion ya fue utilizada en otra cotizacion.')
    if cantidad != solicitud.cantidad_autorizada:
        raise ValidationError('La cantidad no coincide con la cantidad autorizada para el descuento.')

    monto = monto_descuento_unitario(precio_principal, solicitud.porcentaje)
    return {
        'solicitud_id': solicitud.pk,
        'porcentaje': str(solicitud.porcentaje),
        'cantidad_autorizada': solicitud.cantidad_autorizada,
        'monto_por_unidad': str(monto),
        'monto_total': str(monto * cantidad),
    }


def registrar_descuentos_aplicados(*, snapshot, cotizacion, usuario):
    """Consumir cada aprobacion una sola vez, como parte de la misma transaccion."""
    for linea in snapshot.get('lineas', []):
        descuento = linea.get('descuento_aprobado')
        if not descuento:
            continue
        pk = descuento['solicitud_id']
        actualizadas = SolicitudDescuento.objects.filter(
            pk=pk, vendedor=usuario, estado='aprobado', cotizacion_aplicada__isnull=True,
        ).update(cotizacion_aplicada=cotizacion)
        if actualizadas != 1:
            raise ValidationError('Autorizacion de descuento utilizada o modificada; no se emitio la proforma.')
        RegistroAuditoriaComercial.objects.create(
            actor=usuario, entidad='descuento', objeto_id=pk,
            accion='aplicar_en_cotizacion',
            detalle={'cotizacion_id': cotizacion.pk, 'numero': cotizacion.numero,
                     'porcentaje': descuento['porcentaje'],
                     'monto_total': descuento['monto_total']},
        )
