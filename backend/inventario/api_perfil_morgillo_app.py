"""Perfil para enrutamiento de roles. La autorización real permanece en Django."""
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Count, Sum
from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .cotizaciones import CotizacionApp


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def mi_perfil_morgillo_app(request):
    u = request.user
    grupos = set(u.groups.values_list('name', flat=True))
    if u.is_superuser:
        rol = 'Administrador_General'
    elif 'Administrador_App' in grupos:
        rol = 'Administrador_App'
    elif 'Vendedor' in grupos or 'Vendedor_App' in grupos:
        rol = 'Vendedor'
    elif 'Tecnico' in grupos:
        rol = 'Tecnico'
    elif 'Cliente' in grupos:
        rol = 'Cliente'
    else:
        rol = 'Sin_rol'
    sede = None
    try:
        perfil = u.perfil_morgillo
        if perfil.sede_id:
            sede = {'id': perfil.sede_id, 'nombre': perfil.sede.name}
    except ObjectDoesNotExist:
        pass
    response = Response({
        'id': u.pk, 'usuario': u.username, 'rol': rol, 'sede': sede,
        'activo': u.is_active,
        'puede_cotizar': u.has_perm('inventario.emitir_cotizacion_app'),
    })
    response['Cache-Control'] = 'private, no-store'
    return response


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def dashboard_vendedor_morgillo_app(request):
    u = request.user
    if not u.has_perm('inventario.emitir_cotizacion_app'):
        return Response({'detalle': 'Sin permiso de vendedor.'}, status=403)
    ahora = timezone.localtime(timezone.now())
    resultados = CotizacionApp.objects.filter(
        vendedor=u, fecha_emision__year=ahora.year,
        fecha_emision__month=ahora.month,
        estado='emitida',
    ).aggregate(cotizaciones=Count('id'), monto_cotizado_usd=Sum('total'))
    # Ventas reales = cierres confirmados por un administrador, no proformas.
    from decimal import Decimal
    from ventas_one.models import OportunidadComercial, MetaVendedor
    cierres = OportunidadComercial.objects.filter(
        vendedor=u, estado='ganada',
        confirmado_en__year=ahora.year, confirmado_en__month=ahora.month,
    ).aggregate(cantidad=Count('pk'), monto=Sum('monto_confirmado'))
    meta = MetaVendedor.objects.filter(
        vendedor=u, mes__year=ahora.year, mes__month=ahora.month,
    ).first()
    objetivo = meta.objetivo_usd if meta else None
    vendido = cierres['monto'] or Decimal('0.00')
    avance = (vendido * Decimal('100') / objetivo).quantize(Decimal('0.01')) if objetivo else None
    response = Response({
        'periodo': ahora.strftime('%Y-%m'),
        'cotizaciones_mes': resultados['cotizaciones'] or 0,
        'monto_cotizado_usd': str(resultados['monto_cotizado_usd'] or 0),
        'ventas_cerradas': cierres['cantidad'] or 0,
        'monto_ventas_confirmadas_usd': str(vendido),
        'meta_comercial': str(objetivo) if objetivo is not None else None,
        'avance_meta_pct': str(avance) if avance is not None else None,
    })
    response['Cache-Control'] = 'private, no-store'
    return response
