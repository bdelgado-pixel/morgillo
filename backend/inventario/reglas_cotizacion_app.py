"""Reglas monetarias del cotizador anterior, ahora con Decimal.

Importes monetarios en USD con dos decimales; no se utiliza float.
Corresponde a server/commercial.mjs::amounts() del cotizador original.
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

CENTAVO = Decimal('0.01')
IGV = Decimal('0.18')
MODOS = frozenset({'excluded', 'included', 'added', 'exempt'})


def dinero(valor):
    try:
        if isinstance(valor, bool):
            raise ValueError('Importe no válido')
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError('Importe no válido') from exc
    if not numero.is_finite() or numero < 0 or numero > Decimal('1000000000'):
        raise ValueError('Importe fuera de rango')
    if numero != numero.quantize(CENTAVO):
        raise ValueError('El importe admite hasta dos decimales')
    return numero


def desglosar(importe, modo):
    """Mismo tratamiento que la app antigua, con redondeo mitad arriba.

    excluded: importe sin IGV, NO sumar automáticamente.
    included: IGV ya incluido, desglosar sobre total.
    added: agregar 18 %.
    exempt: exonerado, no sumar IGV.
    """
    importe = dinero(importe)
    if modo not in MODOS:
        raise ValueError('Tratamiento de IGV desconocido')
    if modo == 'included':
        base = (importe / (Decimal('1') + IGV)).quantize(CENTAVO, rounding=ROUND_HALF_UP)
        return {'base': base, 'igv': importe - base, 'total': importe}
    if modo == 'added':
        impuesto = (importe * IGV).quantize(CENTAVO, rounding=ROUND_HALF_UP)
        return {'base': importe, 'igv': impuesto, 'total': importe + impuesto}
    return {'base': importe, 'igv': Decimal('0.00'), 'total': importe}
