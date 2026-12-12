"""Pruebas monetarias sin requerir productos ni PDF; la integracion API se prueba localmente."""
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from ventas_one.integracion_descuentos import monto_descuento_unitario
from inventario.reglas_cotizacion_app import desglosar


class CalculosDescuentosTests(SimpleTestCase):
    def test_cinco_por_ciento(self):
        self.assertEqual(monto_descuento_unitario('20000.00', '5.00'), Decimal('1000.00'))

    def test_descuento_aplica_solo_al_equipo_no_opciones(self):
        precio_final = Decimal('20000.00') + Decimal('1500.00') - monto_descuento_unitario('20000', '5')
        self.assertEqual(desglosar(precio_final, 'exempt')['total'], Decimal('20500.00'))

    def test_igv_agregado_tras_descuento(self):
        precio_final = Decimal('100.00') - monto_descuento_unitario('100', '10')
        self.assertEqual(desglosar(precio_final, 'added')['total'], Decimal('106.20'))

    def test_igv_incluido_tras_descuento(self):
        precio_final = Decimal('118.00') - monto_descuento_unitario('118', '10')
        self.assertEqual(desglosar(precio_final, 'included')['total'], Decimal('106.20'))

    def test_porcentaje_invalido(self):
        for p in ('0', '100.01', '-1', 'NaN'):
            with self.assertRaises(ValidationError):
                monto_descuento_unitario('100', p)

    def test_cantidad_no_altera_redondeo_unitario(self):
        self.assertEqual(monto_descuento_unitario('19.99', '5'), Decimal('1.00'))
