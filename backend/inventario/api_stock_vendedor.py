"""Stock comercial de lectura: respeta permisos y mantiene las claves antiguas.

'cantidad' es stock disponible; las unidades reservadas y las que estan
fisicamente en feria se informan por separado. No modifica inventarios.
"""
from django.db.models import Count, Q
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import UnidadMaquinaria, StockImplemento
from .usuarios import PerfilMorgillo


def _respuesta(data, status=200):
    r = Response(data, status=status)
    r['Cache-Control'] = 'private, no-store'
    return r


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def stock_vendedor_app(request):
    u = request.user
    maquinaria_autorizada = u.has_perm('inventario.view_unidadmaquinaria')
    implementos_autorizados = u.has_perm('inventario.view_stockimplemento')
    if not maquinaria_autorizada and not implementos_autorizados:
        return _respuesta({'detalle': 'Sin permiso para consultar stock.'}, 403)

    sede = request.query_params.get('sede_id')
    if sede not in (None, ''):
        if not sede.isdecimal() or not 1 <= int(sede) <= 2147483647:
            return _respuesta({'detalle': 'sede_id invalida.'}, 400)
        sede = int(sede)
    elif request.query_params.get('mi_sede') == '1':
        sede = PerfilMorgillo.objects.filter(usuario=u).values_list('sede_id', flat=True).first()
        if sede is None:
            return _respuesta({'detalle': 'El usuario no tiene sede asignada.'}, 400)
    else:
        sede = None  # Como la API anterior: permite ver otras sedes a usuarios con permiso.

    maquinaria = []
    implementos = []
    if maquinaria_autorizada:
        qs = UnidadMaquinaria.objects.filter(estado__in=['disponible', 'reservada', 'en_feria'])
        if sede is not None:
            qs = qs.filter(sede_id=sede)
        maquinaria = list(
            qs.values('producto_id', 'sede_id', 'sede__name')
            .annotate(
                cantidad=Count('pk', filter=Q(estado='disponible')),
                reservadas=Count('pk', filter=Q(estado='reservada')),
                en_feria=Count('pk', filter=Q(estado='en_feria')),
            )
            .order_by('producto_id', 'sede_id')
        )

    if implementos_autorizados:
        qs = StockImplemento.objects.all()
        if sede is not None:
            qs = qs.filter(sede_id=sede)
        implementos = list(qs.values(
            'producto_id', 'sede_id', 'sede__name', 'cantidad', 'stock_minimo',
        ).order_by('producto_id', 'sede_id'))
        for fila in implementos:
            fila['stock_bajo'] = fila['cantidad'] <= fila['stock_minimo']

    return _respuesta({
        'sede_id': sede,
        'maquinaria': maquinaria,
        'implementos': implementos,
        'nota': 'cantidad indica stock disponible; reservadas y en_feria son informativas.',
    })
