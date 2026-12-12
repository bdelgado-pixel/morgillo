from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404

from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import (
    api_view, authentication_classes, permission_classes
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .cotizaciones import CotizacionApp


def cotizaciones_autorizadas(usuario):
    puede_ver_todas = usuario.has_perm(
        "inventario.ver_todas_cotizaciones_app"
    )
    puede_emitir = usuario.has_perm(
        "inventario.emitir_cotizacion_app"
    )

    if not (puede_ver_todas or puede_emitir):
        return None

    consulta = CotizacionApp.objects.all()

    if not puede_ver_todas:
        consulta = consulta.filter(vendedor=usuario)

    return consulta


def resumen(cotizacion):
    return {
        "id": cotizacion.pk,
        "numero": cotizacion.numero,
        "vendedor_id": cotizacion.vendedor_id,
        "cliente": cotizacion.cliente_nombre,
        "zona": cotizacion.zona,
        "empresa_codigo": cotizacion.empresa_codigo,
        "moneda": cotizacion.moneda,
        "total": str(cotizacion.total),
        "estado": cotizacion.estado,
        "fecha_emision": cotizacion.fecha_emision,
        "tiene_pdf": bool(cotizacion.pdf_emitido),
    }


@api_view(["GET"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def cotizaciones_app(request):
    consulta = cotizaciones_autorizadas(request.user)

    if consulta is None:
        return Response(
            {"detalle": "No tienes permiso."},
            status=403,
        )

    paginas = Paginator(
        consulta.order_by("-fecha_emision", "-pk"),
        50,
    )
    pagina = paginas.get_page(
        request.query_params.get("page", "1")
    )

    respuesta = Response({
        "total": paginas.count,
        "pagina": pagina.number,
        "paginas": paginas.num_pages,
        "resultados": [
            resumen(cotizacion) for cotizacion in pagina
        ],
    })
    respuesta["Cache-Control"] = "no-store"
    return respuesta


@api_view(["GET"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def detalle_cotizacion_app(request, cotizacion_id):
    consulta = cotizaciones_autorizadas(request.user)

    if consulta is None:
        return Response(
            {"detalle": "No tienes permiso."},
            status=403,
        )

    cotizacion = get_object_or_404(
        consulta,
        pk=cotizacion_id,
    )

    datos = resumen(cotizacion)
    datos["cliente_documento"] = (
        cotizacion.cliente_documento
    )
    datos["datos_emision"] = (
        cotizacion.datos_emision
    )

    # El HTML y el PDF se entregaran mas adelante
    # mediante rutas privadas con control de acceso.

    respuesta = Response(datos)
    respuesta["Cache-Control"] = "no-store"
    return respuesta