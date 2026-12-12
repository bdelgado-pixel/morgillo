from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import (
    api_view, authentication_classes, permission_classes
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from content.models import Product
from .precios import PrecioApp
from .servicios_precios import cambiar_precio_directo


@api_view(["GET"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def precios_app(request):
    if not request.user.has_perm(
        "inventario.consultar_precio_app"
    ):
        return Response(
            {"detalle": "Sin permiso para consultar precios."},
            status=status.HTTP_403_FORBIDDEN,
        )

    consulta = PrecioApp.objects.order_by("producto_id")
    paginador = Paginator(consulta, 50)
    pagina = paginador.get_page(
        request.query_params.get("page", "1")
    )

    respuesta = Response({
        "total": paginador.count,
        "pagina": pagina.number,
        "paginas": paginador.num_pages,
        "resultados": [
            {
                "producto_id": precio.producto_id,
                "moneda": precio.moneda,
                "monto": str(precio.monto),
                "version": precio.version,
                "actualizado_en": precio.actualizado_en,
            }
            for precio in pagina
        ],
    })
    respuesta["Cache-Control"] = "no-store"
    return respuesta


@api_view(["PUT"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def actualizar_precio_app(request, producto_id):
    if not request.user.has_perm(
        "inventario.gestionar_precio_app"
    ):
        return Response(
            {"detalle": "Solo un administrador autorizado."},
            status=status.HTTP_403_FORBIDDEN,
        )

    if not isinstance(request.data, dict):
        return Response(
            {"detalle": "Datos invalidos."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        precio = cambiar_precio_directo(
            usuario=request.user,
            producto_id=producto_id,
            moneda=request.data.get("moneda"),
            monto=request.data.get("monto"),
            motivo=request.data.get("motivo"),
        )
    except Product.DoesNotExist:
        return Response(
            {"detalle": "Producto no encontrado."},
            status=status.HTTP_404_NOT_FOUND,
        )
    except ValidationError as error:
        return Response(
            {"errores": error.messages},
            status=status.HTTP_400_BAD_REQUEST,
        )

    respuesta = Response({
        "producto_id": precio.producto_id,
        "moneda": precio.moneda,
        "monto": str(precio.monto),
        "version": precio.version,
        "actualizado_en": precio.actualizado_en,
        "auditoria": "registrada",
    })
    respuesta["Cache-Control"] = "no-store"
    return respuesta