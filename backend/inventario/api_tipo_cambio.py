from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from zoneinfo import ZoneInfo

from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .tc_sunat import RegistroTipoCambioSunatApp
from .tipo_cambio import TipoCambioComercialApp


def fecha_local():
    return datetime.now(ZoneInfo("America/Lima")).date()


def respuesta_segura(datos, estado=200):
    respuesta = Response(datos, status=estado)
    respuesta["Cache-Control"] = "no-store"
    return respuesta


@api_view(["GET"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def tipo_cambio_app(request):
    usuario = request.user

    if not usuario.is_active or not (
        usuario.has_perm("inventario.consultar_precio_app")
        or usuario.has_perm("inventario.gestionar_precio_app")
    ):
        return respuesta_segura(
            {"detalle": "Sin permiso."}, 403
        )

    registro = (
        RegistroTipoCambioSunatApp.objects
        .order_by("-fecha_sunat").first()
    )

    tasa = TipoCambioComercialApp.objects.filter(
        codigo="USD_PEN"
    ).first()

    if registro is None or tasa is None:
        return respuesta_segura(
            {"estado": "sin_datos"}, 503
        )

    dias = (fecha_local() - registro.fecha_sunat).days

    if dias < 0 or dias > 5:
        return respuesta_segura(
            {"estado": "desactualizado"}, 503
        )

    calculado = (
        registro.venta_sunat + Decimal("0.050")
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )

    if (
        registro.valor_morgillo != calculado
        or tasa.soles_por_dolar != calculado
    ):
        return respuesta_segura(
            {"estado": "inconsistente"}, 503
        )

    return respuesta_segura({
        "tipo_cambio_morgillo": f"{calculado:.2f}",
        "moneda": "PEN",
        "fecha_sunat": registro.fecha_sunat.isoformat(),
        "estado": "vigente",
    })