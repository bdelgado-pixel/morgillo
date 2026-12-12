"""Noticias, eventos y campanas del CMS existente, mas avisos internos por sede.

Solo se muestran noticias/eventos publicados. La seleccion de campanas
reutiliza el serializador de la web para mantener las mismas reglas de vigencia.
"""
from django.db.models import Q
from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from content.models import Article, Event
from content.serializers import campaign_payload
from ventas_one.models import AvisoComercial
from ventas_one.security import autorizado, sede_de


def _asset_url(request, obj, campo='image'):
    asset_id = getattr(obj, f'{campo}_id', None)
    return request.build_absolute_uri(f'/api/media/{asset_id}/') if asset_id else None


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def actualidad_vendedor_app(request):
    if not autorizado(request.user):
        return Response({'detalle': 'No autorizado.'}, status=403)

    try:
        limite = int(request.query_params.get('limit', '20'))
        pagina = int(request.query_params.get('page', '1'))
    except (TypeError, ValueError):
        return Response({'detalle': 'page y limit deben ser numeros.'}, status=400)
    if not (1 <= limite <= 40 and 1 <= pagina <= 1000):
        return Response({'detalle': 'page o limit fuera de rango.'}, status=400)
    inicio = (pagina - 1) * limite
    fin = inicio + limite
    hoy = timezone.now()

    articulos = [
        {
            'id': x.pk, 'titulo': x.title, 'slug': x.slug,
            'resumen': x.excerpt, 'publicado_en': x.published_at,
            'imagen': _asset_url(request, x),
        }
        for x in Article.objects.filter(published=True).order_by('-published_at', '-pk')[inicio:fin]
    ]
    eventos = [
        {
            'id': x.pk, 'titulo': x.title, 'slug': x.slug,
            'resumen': x.excerpt, 'inicio': x.start,
            'fin': x.end, 'lugar': x.place,
            'imagen': _asset_url(request, x),
        }
        for x in Event.objects.filter(published=True).order_by('-published_at', '-pk')[inicio:fin]
    ]
    avisos_qs = AvisoComercial.objects.filter(
        publicado=True, visible_desde__lte=hoy,
    ).filter(Q(visible_hasta__isnull=True) | Q(visible_hasta__gte=hoy))
    sede = sede_de(request.user)
    avisos_qs = avisos_qs.filter(sede__isnull=True) if sede is None else avisos_qs.filter(
        Q(sede__isnull=True) | Q(sede_id=sede)
    )
    avisos = [
        {
            'id': x.pk, 'titulo': x.titulo, 'contenido': x.contenido,
            'categoria': x.categoria, 'sede_id': x.sede_id,
            'visible_desde': x.visible_desde,
        }
        for x in avisos_qs.order_by('-visible_desde', '-pk')[inicio:fin]
    ]

    try:
        campanas = campaign_payload()
        cms_disponible = True
    except ValueError:
        campanas = []
        cms_disponible = False

    respuesta = Response({
        'pagina': pagina, 'limite': limite,
        'articulos': articulos, 'eventos': eventos,
        'campanas': campanas,  # Misma estructura que /api/campaigns/ para no duplicar el CMS.
        'avisos': avisos, 'cms_disponible': cms_disponible,
    })
    respuesta['Cache-Control'] = 'private, no-store'
    return respuesta
