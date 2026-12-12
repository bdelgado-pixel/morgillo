"""Emisión transaccional usando exclusivamente precios aprobados del backend.

No se aceptan precios, totales, IGV, códigos de empresa ni HTML del cliente.
El PDF aún debe integrarse sin alterar la plantilla del cotizador anterior.
"""
import re
from decimal import Decimal

from django.core.exceptions import PermissionDenied, ValidationError
from django.contrib.auth import get_user_model
from django.db import transaction
from django.core.files.base import ContentFile
from django.utils import timezone

from content.models import Product
from .cotizaciones import CotizacionApp
from .emisores_cotizacion import EmisorCotizacionApp
from .precios_zona import PrecioZonaApp
from .reglas_cotizacion_app import desglosar, dinero
from .servicios_numeracion import numerar_cotizacion
from .html_cotizacion_app import generar_html_cotizacion
from .pdf_cotizacion_app import generar_pdf_cotizacion
from ventas_one.integracion_descuentos import validar_descuento_aprobado, registrar_descuentos_aplicados


CLAVE_RE = re.compile(r'^[a-zA-Z0-9_.-]{12,100}$')
MONEDA = 'USD'


def _texto(data, key, max_len, *, obligatorio=False):
    v = data.get(key, '')
    if not isinstance(v, str):
        raise ValidationError(f'{key}: debe ser texto.')
    v = v.strip()
    if len(v) > max_len or (obligatorio and not v):
        raise ValidationError(f'{key}: longitud inválida.')
    return v


def _entero(valor, campo, minimo=1, maximo=1000000):
    if not isinstance(valor, int) or isinstance(valor, bool) or not minimo <= valor <= maximo:
        raise ValidationError(f'{campo}: valor inválido.')
    return valor


def _producto_precio(producto_id, version, zona):
    pid = _entero(producto_id, 'producto_id')
    ver = _entero(version, 'version', minimo=1)
    try:
        producto = Product.objects.select_related('brand', 'category').get(pk=pid)
    except Product.DoesNotExist as exc:
        raise ValidationError(f'Producto {pid} no encontrado.') from exc
    try:
        precio = PrecioZonaApp.objects.select_for_update().get(
            producto_id=pid, zona=zona, revisado=True, monto__isnull=False
        )
    except PrecioZonaApp.DoesNotExist as exc:
        raise ValidationError(f'Producto {pid}: precio {zona} sin aprobar.') from exc
    if precio.version != ver:
        raise ValidationError(f'Producto {pid}: el precio cambió. Actualiza el catálogo.')
    if precio.moneda != MONEDA:
        raise ValidationError(f'Producto {pid}: moneda incompatible con la plantilla USD.')
    if not (precio.emisor_ref or '').strip():
        raise ValidationError(f'Producto {pid}: falta empresa emisora.')
    if precio.tax_mode not in ('included', 'excluded', 'added', 'exempt'):
        raise ValidationError(f'Producto {pid}: tratamiento IGV no soportado.')
    try:
        monto = dinero(precio.monto)
    except ValueError as exc:
        raise ValidationError(f'Producto {pid}: {exc}') from exc
    specs = []
    for spec in producto.specifications.order_by('position', 'pk'):
        specs.append({
            'label': spec.label, 'value': spec.value, 'unit': spec.unit,
        })
    return {
        'id': producto.pk,
        'nombre': producto.name,
        'modelo': producto.model,
        'marca': producto.brand.name if producto.brand_id else '',
        'categoria': producto.category.name if producto.category_id else '',
        'descripcion': producto.description or '',
        'especificaciones': specs,
        'precio': monto,
        'version_precio': ver,
        'tax_mode': precio.tax_mode,
        'emisor_ref': precio.emisor_ref.strip(),
    }


def _serializable_linea(linea):
    def item(p):
        return {k: str(v) if isinstance(v, Decimal) else v for k, v in p.items()}
    result = item({k: v for k, v in linea.items() if k != 'opciones'})
    result['opciones'] = [item(x) for x in linea['opciones']]
    return result


def construir_snapshot(datos, *, usuario=None):
    if not isinstance(datos, dict):
        raise ValidationError('El cuerpo debe ser un objeto JSON.')
    if datos.get('zona') not in ('S', 'C'):
        raise ValidationError('Selecciona zona S (Selva) o C (Costa).')
    zona = datos['zona']
    cliente = datos.get('cliente')
    if not isinstance(cliente, dict):
        raise ValidationError('Faltan datos del cliente.')
    c = {
        'nombre': _texto(cliente, 'nombre', 180, obligatorio=True),
        'documento': _texto(cliente, 'documento', 40),
        'direccion': _texto(cliente, 'direccion', 300),
        'telefono': _texto(cliente, 'telefono', 50),
        'atencion': _texto(cliente, 'atencion', 180),
    }
    # MORGILLO_ONE_FLUJOS_CONDICIONES_V1
    cliente_id = datos.get('cliente_id')
    if cliente_id is not None:
        if usuario is None:
            raise ValidationError('La seleccion de cliente requiere usuario autenticado.')
        from ventas_one.models import ClienteComercial
        cliente_id = _entero(cliente_id, 'cliente_id')
        try:
            cliente_crm = ClienteComercial.objects.get(
                pk=cliente_id, vendedor=usuario, archivado=False)
        except ClienteComercial.DoesNotExist as exc:
            raise ValidationError('Cliente CRM no disponible.') from exc
        if (cliente_crm.nombre.strip().casefold() != c['nombre'].casefold() or
                cliente_crm.documento.strip() != c['documento']):
            raise ValidationError('La cotizacion no corresponde al cliente CRM seleccionado.')
    condiciones = datos.get('condiciones_comerciales', {})
    if not isinstance(condiciones, dict):
        raise ValidationError('condiciones_comerciales debe ser un objeto JSON.')
    campos_condicion = {'vigencia_dias', 'garantia', 'entrega'}
    if not set(condiciones).issubset(campos_condicion):
        raise ValidationError('Las condiciones incluyen campos no permitidos.')
    vigencia = condiciones.get('vigencia_dias')
    if vigencia is not None:
        vigencia = _entero(vigencia, 'vigencia_dias', minimo=1, maximo=365)
    condiciones = {
        'vigencia_dias': vigencia,
        'garantia': _texto(condiciones, 'garantia', 180),
        'entrega': _texto(condiciones, 'entrega', 240),
    }
    notas = _texto(datos, 'notas', 4000)
    items = datos.get('items')
    if not isinstance(items, list) or not 1 <= len(items) <= 30:
        raise ValidationError('Selecciona entre 1 y 30 equipos.')
    lineas = []
    aprobaciones_usadas = set()
    emisor_ref = None
    total = Decimal('0.00')
    for n, pedido in enumerate(items, start=1):
        if not isinstance(pedido, dict):
            raise ValidationError(f'Línea {n}: contenido inválido.')
        cantidad = _entero(pedido.get('cantidad'), 'cantidad', maximo=1000)
        principal = _producto_precio(pedido.get('producto_id'), pedido.get('version'), zona)
        for campo_prohibido in ('descuento_pct', 'descuento_porcentaje', 'precio_unitario', 'total'):
            if campo_prohibido in pedido:
                raise ValidationError('No envies precios ni descuentos calculados desde la aplicacion.')
        descuento_aprobado = None
        if 'solicitud_descuento_id' in pedido:
            if usuario is None:
                raise ValidationError('Falta usuario autenticado para validar descuento.')
            autorizacion_id = _entero(pedido['solicitud_descuento_id'], 'solicitud_descuento_id')
            if autorizacion_id in aprobaciones_usadas:
                raise ValidationError('No puedes aplicar la misma autorizacion a varias lineas.')
            aprobaciones_usadas.add(autorizacion_id)
            descuento_aprobado = validar_descuento_aprobado(
                usuario=usuario, datos=datos, cliente_documento=c['documento'],
                cliente_nombre=c['nombre'], solicitud_id=autorizacion_id,
                producto_id=principal['id'], version=principal['version_precio'],
                zona=zona, cantidad=cantidad, precio_principal=principal['precio'],
            )
        opciones = pedido.get('opciones', [])
        if not isinstance(opciones, list) or len(opciones) > 8:
            raise ValidationError(f'Línea {n}: máximo ocho implementos/accesorios.')
        ids = set()
        extras = []
        precio_unitario = principal['precio']
        for opcion in opciones:
            if not isinstance(opcion, dict):
                raise ValidationError('Opción de equipo inválida.')
            extra = _producto_precio(opcion.get('producto_id'), opcion.get('version'), zona)
            if extra['id'] == principal['id'] or extra['id'] in ids:
                raise ValidationError('Equipo u opción duplicada en una línea.')
            ids.add(extra['id'])
            if extra['emisor_ref'] != principal['emisor_ref']:
                raise ValidationError('Las opciones deben tener el mismo emisor que su equipo.')
            if extra['tax_mode'] != principal['tax_mode']:
                raise ValidationError('Las opciones deben usar el mismo tratamiento de IGV.')
            extras.append(extra)
            precio_unitario += extra['precio']
        if emisor_ref is None:
            emisor_ref = principal['emisor_ref']
        elif emisor_ref != principal['emisor_ref']:
            raise ValidationError('Una proforma solo puede contener una empresa emisora. Emite otra cotización para la segunda.')
        descuento_unitario = Decimal(descuento_aprobado['monto_por_unidad']) if descuento_aprobado else Decimal('0.00')
        precio_unitario_final = precio_unitario - descuento_unitario
        importe = precio_unitario_final * cantidad
        desglose = desglosar(importe, principal['tax_mode'])
        total += desglose['total']
        linea = {
            **principal,
            'cantidad': cantidad,
            'precio_unitario_configurado': precio_unitario,
            'precio_unitario_final': precio_unitario_final,
            'descuento_aprobado': descuento_aprobado,
            'base': desglose['base'], 'igv': desglose['igv'],
            'total': desglose['total'], 'opciones': extras,
        }
        lineas.append(_serializable_linea(linea))
    if not total or total > Decimal('999999999999.99'):
        raise ValidationError('El total debe ser positivo y estar dentro del límite permitido.')
    try:
        emisor = EmisorCotizacionApp.objects.get(referencia=emisor_ref, activo=True)
    except EmisorCotizacionApp.DoesNotExist as exc:
        raise ValidationError(f'No hay empresa emisora activa configurada para {emisor_ref}.') from exc
    emisor.full_clean()
    if not emisor.razon_social or not emisor.ruc:
        raise ValidationError('El emisor requiere razón social y RUC.')
    return {
        'cliente': c, 'cliente_id': cliente_id, 'zona': zona, 'moneda': MONEDA,
        'condiciones_comerciales': condiciones, 'notas': notas,
        'emisor': {
            'referencia': emisor.referencia,
            'codigo': emisor.codigo, 'razon_social': emisor.razon_social,
            'ruc': emisor.ruc, 'datos_bancarios': emisor.datos_bancarios,
            'pie_documento': emisor.pie_documento,
        },
        'lineas': lineas,
        'total': str(total),
        'fecha_emision': timezone.localtime().isoformat(),
    }


@transaction.atomic
def emitir_cotizacion(*, usuario, datos):
    if not (usuario and usuario.is_authenticated and usuario.is_active and
            usuario.has_perm('inventario.emitir_cotizacion_app')):
        raise PermissionDenied('No tienes permiso para emitir proformas.')
    if not isinstance(datos, dict):
        raise ValidationError('Solicitud inválida.')
    clave = _texto(datos, 'clave_solicitud', 100, obligatorio=True)
    if not CLAVE_RE.fullmatch(clave):
        raise ValidationError('clave_solicitud debe ser un identificador de 12 a 100 caracteres.')
    # Serializa los reintentos del mismo vendedor antes de verificar la clave.
    get_user_model().objects.select_for_update().get(pk=usuario.pk)
    anterior = CotizacionApp.objects.filter(vendedor=usuario, clave_solicitud=clave).first()
    if anterior:
        return anterior, False

    snapshot = construir_snapshot(datos, usuario=usuario)
    # El numerador existente exige html_emitido antes de otorgar un número.
    # El número se sustituye dentro de la misma transacción.
    html = generar_html_cotizacion(snapshot, numero='NÚMERO PENDIENTE')
    cotizacion = CotizacionApp.objects.create(
        vendedor=usuario, clave_solicitud=clave,
        cliente_nombre=snapshot['cliente']['nombre'],
        cliente_documento=snapshot['cliente']['documento'],
        zona=snapshot['zona'], empresa_codigo=snapshot['emisor']['codigo'],
        moneda=MONEDA, total=Decimal(snapshot['total']),
        estado='emitida', datos_emision=snapshot, html_emitido=html,
    )
    cotizacion = numerar_cotizacion(usuario=usuario, cotizacion_id=cotizacion.pk)
    cotizacion.html_emitido = generar_html_cotizacion(snapshot, numero=cotizacion.numero)
    # Fallar y revertir la emisión si no se puede generar el PDF.
    pdf = generar_pdf_cotizacion(cotizacion.html_emitido)
    cotizacion.pdf_emitido.save(
        f"Cotizacion-{cotizacion.numero}.pdf", ContentFile(pdf), save=False
    )
    cotizacion.save(update_fields=['html_emitido', 'pdf_emitido'])
    registrar_descuentos_aplicados(snapshot=snapshot, cotizacion=cotizacion, usuario=usuario)
    return cotizacion, True
