"""API adicional: emisión transaccional, descarga del PDF y HTML original."""
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .cotizaciones import CotizacionApp
from .pdf_cotizacion_app import RenderizadorPDFNoDisponible
from .servicio_emision_cotizacion_app import emitir_cotizacion


def _puede_ver(usuario, cotizacion):
    return (
        usuario.has_perm('inventario.ver_todas_cotizaciones_app')
        or cotizacion.vendedor_id == usuario.pk
    ) and (
        usuario.has_perm('inventario.emitir_cotizacion_app')
        or usuario.has_perm('inventario.ver_todas_cotizaciones_app')
    )


def _resumen(c):
    return {
        'id': c.pk, 'numero': c.numero, 'cliente': c.cliente_nombre,
        'total': str(c.total), 'moneda': c.moneda, 'zona': c.zona,
        'fecha_emision': c.fecha_emision,
        'tiene_pdf': bool(c.pdf_emitido), 'estado': c.estado,
    }


@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def crear_cotizacion_app(request):
    try:
        c, creada = emitir_cotizacion(usuario=request.user, datos=request.data)
    except PermissionDenied:
        return Response({'detalle': 'Sin permiso para emitir cotizaciones.'}, status=403)
    except ValidationError as exc:
        return Response({'errores': exc.messages}, status=400)
    except RenderizadorPDFNoDisponible as exc:
        return Response({'detalle': str(exc)}, status=503)
    response = Response(_resumen(c), status=201 if creada else 200)
    response['Cache-Control'] = 'no-store'
    return response


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def pdf_cotizacion_app(request, cotizacion_id):
    c = get_object_or_404(CotizacionApp, pk=cotizacion_id)
    if not _puede_ver(request.user, c):
        return Response({'detalle': 'Cotización no encontrada.'}, status=404)
    if not c.pdf_emitido:
        return Response({'detalle': 'PDF todavía no disponible.'}, status=503)
    respuesta = FileResponse(
        c.pdf_emitido.open('rb'), as_attachment=True,
        filename=f'Cotizacion-{c.numero}.pdf', content_type='application/pdf'
    )
    respuesta['Cache-Control'] = 'private, no-store'
    respuesta['X-Content-Type-Options'] = 'nosniff'
    return respuesta


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def html_cotizacion_app(request, cotizacion_id):
    c = get_object_or_404(CotizacionApp, pk=cotizacion_id)
    if not _puede_ver(request.user, c):
        return Response({'detalle': 'Cotización no encontrada.'}, status=404)
    respuesta = HttpResponse(c.html_emitido, content_type='text/html; charset=utf-8')
    respuesta['Content-Security-Policy'] = "default-src 'none'; style-src 'unsafe-inline'; img-src data:"
    respuesta['Cache-Control'] = 'private, no-store'
    return respuesta
