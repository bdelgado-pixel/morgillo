from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import (
    api_view, authentication_classes, permission_classes
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from content.models import Product
from .precios_zona import PrecioZonaApp
from .servicios_precios_zona import guardar_precio_zona


def serializar(precio):
    return {
        "producto_id": precio.producto_id,
        "zona": precio.zona,
        "moneda": precio.moneda,
        "monto": (
            str(precio.monto)
            if precio.monto is not None else None
        ),
        "tax_mode": precio.tax_mode,
        "emisor_ref": precio.emisor_ref,
        "revisado": precio.revisado,
        "version": precio.version,
        "actualizado_en": precio.actualizado_en,
    }


@api_view(["GET"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def listar_precios_zona(request):
    usuario = request.user

    administrador = usuario.has_perm(
        "inventario.gestionar_precio_app"
    )

    if not (
        administrador
        or usuario.has_perm("inventario.consultar_precio_app")
    ):
        return Response(
            {"detalle": "Sin permiso para consultar precios."},
            status=403,
        )

    consulta = PrecioZonaApp.objects.all()

    # El vendedor solo recibe precios aprobados
    # con monto y empresa definidos.
    if not administrador:
        consulta = consulta.filter(
            revisado=True,
            monto__isnull=False,
        ).exclude(emisor_ref="")

    zona = request.query_params.get("zona")

    if zona:
        if zona not in ("S", "C"):
            return Response(
                {"detalle": "Zona invalida."},
                status=400,
            )
        consulta = consulta.filter(zona=zona)

    producto_id = request.query_params.get("producto_id")

    if producto_id is not None:
        if not producto_id.isdecimal() or int(producto_id) < 1:
            return Response(
                {"detalle": "Producto invalido."},
                status=400,
            )
        consulta = consulta.filter(producto_id=int(producto_id))

    paginador = Paginator(
        consulta.order_by("producto_id", "zona"),
        50,
    )

    pagina = paginador.get_page(
        request.query_params.get("page", "1")
    )

    respuesta = Response({
        "total": paginador.count,
        "pagina": pagina.number,
        "paginas": paginador.num_pages,
        "resultados": [
            serializar(precio) for precio in pagina
        ],
    })
    respuesta["Cache-Control"] = "no-store"

    return respuesta


@api_view(["PUT"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def actualizar_precio_zona(request, producto_id, zona):
    if not request.user.has_perm(
        "inventario.gestionar_precio_app"
    ):
        return Response(
            {"detalle": "Solo el administrador autorizado."},
            status=403,
        )

    if not isinstance(request.data, dict):
        return Response(
            {"detalle": "Se requiere un objeto JSON."},
            status=400,
        )

    campos = {
        "moneda",
        "monto",
        "tax_mode",
        "emisor_ref",
        "revisado",
        "motivo",
    }

    faltantes = campos - set(request.data)

    if faltantes:
        return Response(
            {"detalle": "Faltan campos.", "campos": sorted(faltantes)},
            status=400,
        )

    try:
        precio = guardar_precio_zona(
            usuario=request.user,
            producto_id=producto_id,
            zona=zona,
            moneda=request.data["moneda"],
            monto=request.data["monto"],
            tax_mode=request.data["tax_mode"],
            emisor_ref=request.data["emisor_ref"],
            revisado=request.data["revisado"],
            motivo=request.data["motivo"],
        )
    except Product.DoesNotExist:
        return Response(
            {"detalle": "Producto no encontrado."},
            status=404,
        )
    except ValidationError as error:
        return Response(
            {"errores": error.messages},
            status=400,
        )

    respuesta = Response({
        **serializar(precio),
        "auditoria": "registrada",
    })
    respuesta["Cache-Control"] = "no-store"

    return respuesta