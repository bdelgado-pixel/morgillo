"""Consultas privadas de proformas y existencias para las pantallas de Vendedor.
Solo lectura; no crea ni altera movimientos de inventario.
"""
from datetime import date
from django.apps import apps
from django.db.models import Q, Count
from django.shortcuts import get_object_or_404
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from content.models import Product
from .cotizaciones import CotizacionApp
from .precios_zona import PrecioZonaApp
from .models import UnidadMaquinaria, StockImplemento
from ventas_one.security import gerente


def res(data, code=200):
    r = Response(data, status=code)
    r['Cache-Control'] = 'private, no-store'
    return r


def pagi(request, default=25, cap=50):
    try:
        page = int(request.query_params.get('page', '1'))
        limit = int(request.query_params.get('limit', str(default)))
    except (ValueError, TypeError):
        return None
    return (page, limit) if 1 <= page <= 1000 and 1 <= limit <= cap else None


def cots_para(user):
    base = CotizacionApp.objects.all()
    if user.has_perm('inventario.ver_todas_cotizaciones_app'):
        return base
    if user.has_perm('inventario.emitir_cotizacion_app'):
        return base.filter(vendedor=user)
    return base.none()


def cot_resumida(c):
    try:
        opp = c.oportunidad_comercial
        opp_id = opp.pk
    except Exception:  # OneToOneField.RelatedObjectDoesNotExist
        opp_id = None
    return {'id': c.pk, 'numero': c.numero, 'cliente': c.cliente_nombre,
            'cliente_documento': c.cliente_documento, 'estado': c.estado,
            'zona': c.zona, 'moneda': c.moneda, 'total': str(c.total),
            'fecha_emision': c.fecha_emision, 'oportunidad_id': opp_id,
            'tiene_pdf': bool(c.pdf_emitido),
            'url_pdf': f'/api/app/cotizaciones/{c.pk}/pdf/' if c.pdf_emitido else None}


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def historial_cotizaciones(request):
    if not (request.user.has_perm('inventario.emitir_cotizacion_app') or
            request.user.has_perm('inventario.ver_todas_cotizaciones_app')):
        return res({'detalle': 'No autorizado.'}, 403)
    parametros = pagi(request)
    if not parametros:
        return res({'detalle': 'page o limit invalido.'}, 400)
    page, limit = parametros
    qs = cots_para(request.user)
    q = str(request.query_params.get('q', '')).strip()[:100]
    if q:
        qs = qs.filter(Q(cliente_nombre__icontains=q) | Q(cliente_documento__icontains=q) | Q(numero__icontains=q))
    zona = request.query_params.get('zona', '')
    if zona:
        if zona not in ('S', 'C'):
            return res({'detalle': 'zona invalida.'}, 400)
        qs = qs.filter(zona=zona)
    estado = request.query_params.get('estado', '')
    if estado:
        if estado not in ('emitida', 'anulada'):
            return res({'detalle': 'estado invalido.'}, 400)
        qs = qs.filter(estado=estado)
    mes = request.query_params.get('mes')
    if mes:
        try:
            parsed = date.fromisoformat(mes + '-01')
        except (TypeError, ValueError):
            return res({'detalle': 'mes debe tener formato YYYY-MM.'}, 400)
        qs = qs.filter(fecha_emision__year=parsed.year, fecha_emision__month=parsed.month)
    if gerente(request.user) and request.query_params.get('vendedor_id'):
        vid = str(request.query_params['vendedor_id'])
        if not vid.isdecimal():
            return res({'detalle': 'vendedor_id invalido.'}, 400)
        qs = qs.filter(vendedor_id=int(vid))
    elif request.query_params.get('vendedor_id'):
        return res({'detalle': 'No puedes filtrar a otros vendedores.'}, 403)
    qs = qs.order_by('-fecha_emision', '-pk')
    desde = (page - 1) * limit
    return res({'total': qs.count(), 'pagina': page, 'limite': limit,
                'resultados': [cot_resumida(x) for x in qs[desde:desde+limit]]})


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def detalle_cotizacion_vendedor(request, pk):
    qs = cots_para(request.user)
    if not qs.exists() and not (request.user.has_perm('inventario.emitir_cotizacion_app') or
                                request.user.has_perm('inventario.ver_todas_cotizaciones_app')):
        return res({'detalle': 'No autorizado.'}, 403)
    c = get_object_or_404(qs, pk=pk)
    return res({'cotizacion': cot_resumida(c),
                'datos_emision': c.datos_emision,
                'url_html': f'/api/app/cotizaciones/{c.pk}/html/',
                'url_pdf': f'/api/app/cotizaciones/{c.pk}/pdf/' if c.pdf_emitido else None})


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def catalogo_filtrado(request):
    if not request.user.has_perm('content.view_product'):
        return res({'detalle': 'Sin permiso de catalogo.'}, 403)
    parametros = pagi(request, default=30)
    if parametros is None:
        return res({'detalle': 'page o limit invalido.'}, 400)
    page, limit = parametros
    qs = Product.objects.select_related('brand', 'category').prefetch_related('gallery')
    if request.query_params.get('incluir_no_publicados') != '1' or not request.user.has_perm('content.change_product'):
        qs = qs.filter(published=True)
    q = str(request.query_params.get('q', '')).strip()[:100]
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(model__icontains=q))
    brand = str(request.query_params.get('marca', '')).strip()[:80]
    if brand:
        qs = qs.filter(brand__slug=brand)
    category = str(request.query_params.get('categoria', '')).strip()[:80]
    if category:
        qs = qs.filter(category__slug=category)
    zona = str(request.query_params.get('zona', '')).strip().upper()
    if zona and zona not in ('S', 'C'):
        return res({'detalle': 'zona debe ser S o C.'}, 400)
    qs = qs.order_by('name', 'pk')
    total = qs.count()
    desde = (page - 1) * limit
    productos = list(qs[desde:desde+limit])
    precios = {}
    if zona and request.user.has_perm('inventario.emitir_cotizacion_app'):
        precios = {p.producto_id: p for p in PrecioZonaApp.objects.filter(
            producto_id__in=[p.pk for p in productos], zona=zona,
            revisado=True, monto__isnull=False,
        )}
    rows = []
    for p in productos:
        foto = next(iter(p.gallery.all()), None)
        precio = precios.get(p.pk)
        rows.append({
            'id': p.pk, 'nombre': p.name, 'modelo': p.model,
            'marca': p.brand.name if p.brand_id else None,
            'marca_slug': p.brand.slug if p.brand_id else None,
            'categoria': p.category.name if p.category_id else None,
            'categoria_slug': p.category.slug if p.category_id else None,
            'imagen': request.build_absolute_uri(f'/api/media/{foto.asset_id}/') if foto else None,
            'precio': ({'monto': str(precio.monto), 'moneda': precio.moneda,
                        'version': precio.version, 'tax_mode': precio.tax_mode}
                       if precio else None),
        })
    return res({'total': total, 'pagina': page, 'limite': limit,
                'zona': zona or None, 'resultados': rows})


def puede_stock(u):
    return (u.has_perm('inventario.view_unidadmaquinaria') or
            u.has_perm('inventario.view_stockimplemento'))


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def detalle_unidad(request, pk):
    if not request.user.has_perm('inventario.view_unidadmaquinaria'):
        return res({'detalle': 'Sin permiso.'}, 403)
    u = get_object_or_404(UnidadMaquinaria.objects.select_related('producto', 'sede'), pk=pk)
    Reserva = apps.get_model('inventario', 'ReservaMaquinaria')
    reservas = Reserva.objects.filter(unidad=u).order_by('-pk')
    mov_modelo = apps.get_model('inventario', 'MovimientoMaquinaria')
    movimientos = mov_modelo.objects.filter(unidad=u).order_by('-fecha', '-pk')[:30]
    from ventas_one.security import gerente
    reserva_lista = [
        {'id': r.pk, 'estado': r.estado, 'fecha_inicio': r.fecha_inicio,
         'fecha_vencimiento': r.fecha_vencimiento,
         'plazo_dias': r.plazo_dias}
        for r in reservas[:20] if gerente(request.user) or r.asesor_id == request.user.pk
    ]
    return res({
        'id': u.pk, 'producto_id': u.producto_id, 'producto': u.producto.name,
        'modelo': u.producto.model, 'sede_id': u.sede_id,
        'sede': u.sede.name, 'numero_serie': u.numero_serie,
        'estado': u.estado, 'feria_actual': u.feria_actual,
        'ubicacion_temporal': u.ubicacion_temporal,
        'fecha_retorno_prevista': u.fecha_retorno_prevista,
        'reservas_visibles': reserva_lista,
        'reservas_totales': reservas.count(),
        'movimientos': [{'id': m.pk, 'tipo': m.tipo,
                         'fecha': m.fecha, 'sede_destino_id': m.sede_destino_id,
                         'feria': m.feria, 'ubicacion': m.ubicacion}
                        for m in movimientos],
        'url_traslados': f'/api/app/traslados/?unidad_id={u.pk}',
    })


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def movimientos_stock(request):
    if not puede_stock(request.user):
        return res({'detalle': 'Sin permiso de stock.'}, 403)
    parametros = pagi(request)
    if not parametros:
        return res({'detalle': 'page o limit invalido.'}, 400)
    page, limit = parametros
    unidad_id = request.query_params.get('unidad_id')
    stock_id = request.query_params.get('stock_id')
    if bool(unidad_id) == bool(stock_id):
        return res({'detalle': 'Indica unidad_id o stock_id, pero no ambos.'}, 400)
    filtro = unidad_id or stock_id
    if not str(filtro).isdecimal():
        return res({'detalle': 'Identificador invalido.'}, 400)
    if unidad_id:
        if not request.user.has_perm('inventario.view_unidadmaquinaria'):
            return res({'detalle': 'Sin permiso de maquinaria.'}, 403)
        u = get_object_or_404(UnidadMaquinaria, pk=int(unidad_id))
        Modelo = apps.get_model('inventario', 'MovimientoMaquinaria')
        qs = Modelo.objects.filter(unidad=u).order_by('-fecha', '-pk')
        def serializar(m):
            return {'id': m.pk, 'tipo': m.tipo, 'fecha': m.fecha,
                    'sede_origen_id': m.sede_origen_id, 'sede_destino_id': m.sede_destino_id,
                    'feria': m.feria, 'ubicacion': m.ubicacion, 'observaciones': m.observaciones}
    else:
        if not request.user.has_perm('inventario.view_stockimplemento'):
            return res({'detalle': 'Sin permiso de implementos.'}, 403)
        stock = get_object_or_404(StockImplemento, pk=int(stock_id))
        Modelo = apps.get_model('inventario', 'MovimientoImplemento')
        qs = Modelo.objects.filter(stock=stock).order_by('-fecha', '-pk')
        def serializar(m):
            return {'id': m.pk, 'tipo': m.tipo, 'fecha': m.fecha,
                    'cantidad': m.cantidad, 'detalle': m.detalle}
    desde = (page - 1) * limit
    return res({'total': qs.count(), 'pagina': page, 'limite': limit,
                'resultados': [serializar(m) for m in qs[desde:desde+limit]],
                'nota': 'Ver trazabilidad GRE en /api/app/traslados/.'})
