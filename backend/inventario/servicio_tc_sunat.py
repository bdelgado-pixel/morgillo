import json
import os
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError
from django.db import transaction

from .auditoria import AuditoriaEvento
from .tc_sunat import RegistroTipoCambioSunatApp
from .tipo_cambio import TipoCambioComercialApp


MARGEN = Decimal("0.050")
URL = "https://api.apis.net.pe/v1/tipo-cambio-sunat"
LIMA = ZoneInfo("America/Lima")


def validar_respuesta(data, hoy=None):
    if not isinstance(data, dict):
        raise ValidationError("Respuesta invalida.")

    if data.get("moneda") != "USD":
        raise ValidationError("Moneda inesperada.")

    if str(data.get("fuente", "")).lower() != "sunat":
        raise ValidationError("Fuente inesperada.")

    try:
        fecha = date.fromisoformat(data["fecha"])

        valor = data["venta"]
        if isinstance(valor, bool):
            raise ValueError("Valor booleano")

        venta = Decimal(str(valor))

        if (
            not venta.is_finite()
            or not Decimal("2.500") <= venta <= Decimal("6.000")
            or venta != venta.quantize(Decimal("0.001"))
        ):
            raise ValueError("Valor fuera de rango")

    except (KeyError, TypeError, ValueError, InvalidOperation):
        raise ValidationError("Fecha o venta SUNAT invalida.")

    hoy = hoy or datetime.now(LIMA).date()
    antiguedad = (hoy - fecha).days

    if antiguedad < 0 or antiguedad > 5:
        raise ValidationError(
            "Dato SUNAT fuera de la vigencia permitida. "
            "Requiere revision."
        )

    morgillo = (venta + MARGEN).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )

    return fecha, venta, morgillo


def consultar_proveedor():
    solicitud = Request(
        URL,
        headers={
            "Accept": "application/json",
            "User-Agent": "MorgilloOne/1.0",
        },
    )

    try:
        with urlopen(solicitud, timeout=15) as respuesta:
            cuerpo = respuesta.read(16385)

        if len(cuerpo) > 16384:
            raise ValueError("Respuesta demasiado grande.")

        datos = json.loads(cuerpo.decode("utf-8"))

    except (
        HTTPError,
        URLError,
        TimeoutError,
        UnicodeError,
        json.JSONDecodeError,
    ) as error:
        raise ValueError(
            "No se pudo consultar el tipo de cambio."
        ) from error

    if (
        not isinstance(datos, dict)
        or "fecha" not in datos
        or "venta" not in datos
    ):
        raise ValueError(
            "El proveedor devolvio datos incompletos."
        )

    return {
        "fecha": datos["fecha"],
        "venta": datos["venta"],
        "moneda": "USD",
        "fuente": "sunat",
        "proveedor": "apis.net.pe",
    }

@transaction.atomic
def guardar_actualizacion(data):
    fecha, venta, morgillo = validar_respuesta(data)

    ultimo = (
        RegistroTipoCambioSunatApp.objects
        .select_for_update()
        .order_by("-fecha_sunat")
        .first()
    )

    if ultimo:
        if fecha < ultimo.fecha_sunat:
            raise ValidationError(
                "El proveedor devolvio una fecha anterior."
            )

        if (
            fecha == ultimo.fecha_sunat
            and venta != ultimo.venta_sunat
        ):
            raise ValidationError(
                "SUNAT cambio el valor de una fecha ya registrada. "
                "Se requiere revision."
            )

        if (
            fecha > ultimo.fecha_sunat
            and abs(venta - ultimo.venta_sunat)
            > Decimal("0.250")
        ):
            raise ValidationError(
                "Variacion inusual del dolar. "
                "Se requiere revision."
            )

    registro, nuevo = (
        RegistroTipoCambioSunatApp.objects.get_or_create(
            fecha_sunat=fecha,
            defaults={
                "venta_sunat": venta,
                "valor_morgillo": morgillo,
            },
        )
    )

    if (
        registro.venta_sunat != venta
        or registro.valor_morgillo != morgillo
    ):
        raise ValidationError(
            "Existe un registro incompatible para esta fecha."
        )

    actual, creado = (
        TipoCambioComercialApp.objects
        .select_for_update()
        .get_or_create(
            codigo="USD_PEN",
            defaults={
                "soles_por_dolar": morgillo,
            },
        )
    )

    cambio_valor = actual.soles_por_dolar != morgillo

    if creado:
        anterior = None
    else:
        anterior = str(actual.soles_por_dolar)

    if cambio_valor:
        actual.soles_por_dolar = morgillo
        actual.version += 1
        actual.save(update_fields=[
            "soles_por_dolar",
            "version",
            "actualizado_en",
        ])

    if nuevo or creado or cambio_valor:
        AuditoriaEvento.objects.create(
            actor=None,
            actor_usuario="SISTEMA",
            accion="PRECIO",
            entidad="TipoCambioComercialApp",
            objeto_id=str(actual.pk),
            valor_anterior={
                "soles_por_dolar": anterior,
            },
            valor_nuevo={
                "fecha_sunat": fecha.isoformat(),
                "venta_sunat": str(venta),
                "margen": str(MARGEN),
                "soles_por_dolar": str(morgillo),
                "version": actual.version,
            },
            motivo="Sincronizacion automatica de tipo de cambio",
        )

    return {
        "fecha": fecha.isoformat(),
        "sunat": str(venta),
        "morgillo": str(morgillo),
        "actualizado": nuevo or creado or cambio_valor,
    }