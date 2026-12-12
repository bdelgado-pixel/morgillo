"""Pruebas de contrato de las pantallas del Vendedor sobre base de pruebas Django."""
from decimal import Decimal
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from inventario.cotizaciones import CotizacionApp
from ventas_one.models import (ClienteComercial, OportunidadComercial, ActividadComercial,
                               AvisoComercial, LecturaAvisoVendedor)


@override_settings(ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'])
class FlujosVendedorTests(TestCase):
    def setUp(self):
        Usuario = get_user_model()
        grupo, _ = Group.objects.get_or_create(name='Vendedor')
        self.v1 = Usuario.objects.create_user('vendedor_flujo_a', password='Clave#Fuerte2026', email='a@example.test')
        self.v2 = Usuario.objects.create_user('vendedor_flujo_b', password='Clave#Fuerte2026', email='b@example.test')
        for u in (self.v1, self.v2):
            u.groups.add(grupo)
            u.user_permissions.add(Permission.objects.get(
                content_type__app_label='inventario', codename='emitir_cotizacion_app'))
        self.cli = ClienteComercial.objects.create(vendedor=self.v1, nombre='Cliente Uno SAC', documento='20111111111')
        self.cli_otro = ClienteComercial.objects.create(vendedor=self.v2, nombre='Cliente Dos SAC', documento='20222222222')
        self.client1 = APIClient()
        self.client1.credentials(HTTP_AUTHORIZATION='Token ' + Token.objects.get_or_create(user=self.v1)[0].key)
        self.client2 = APIClient()
        self.client2.credentials(HTTP_AUTHORIZATION='Token ' + Token.objects.get_or_create(user=self.v2)[0].key)

    def cot(self, u, cliente, clave):
        return CotizacionApp.objects.create(
            vendedor=u, clave_solicitud=clave, numero='TEST-' + clave,
            cliente_nombre=cliente.nombre, cliente_documento=cliente.documento,
            zona='S', empresa_codigo='1', moneda='USD', total=Decimal('25000.00'),
            estado='emitida', datos_emision={
                'cliente': {'nombre': cliente.nombre, 'documento': cliente.documento},
                'cliente_id': cliente.pk,
            }, html_emitido='<html>Prueba</html>',
        )

    def test_ficha_no_revela_otro_cliente(self):
        ok = self.client1.get(f'/api/app/comercial/clientes/{self.cli.pk}/ficha/')
        self.assertEqual(ok.status_code, 200, getattr(ok, 'data', None))
        self.assertEqual(ok.data['cliente']['id'], self.cli.pk)
        self.assertEqual(self.client1.get(f'/api/app/comercial/clientes/{self.cli_otro.pk}/ficha/').status_code, 404)
        self.assertIn(APIClient().get(f'/api/app/comercial/clientes/{self.cli.pk}/ficha/').status_code, (401, 403))

    def test_timeline_incluye_cotizacion_y_actividad(self):
        cot = self.cot(self.v1, self.cli, 'clave-larga-a0001')
        ActividadComercial.objects.create(vendedor=self.v1, cliente=self.cli,
            tipo='llamada', descripcion='Llamada de seguimiento', programada_para=timezone.now())
        r = self.client1.get(f'/api/app/comercial/clientes/{self.cli.pk}/historial/')
        self.assertEqual(r.status_code, 200, r.data)
        tipos = {e['tipo'] for e in r.data['resultados']}
        self.assertIn('cotizacion', tipos)
        self.assertIn('actividad', tipos)
        self.assertEqual(self.client2.get(f'/api/app/comercial/clientes/{self.cli.pk}/historial/').status_code, 404)

    def test_historial_cotizaciones_solo_propias(self):
        propia = self.cot(self.v1, self.cli, 'clave-larga-a0002')
        ajena = self.cot(self.v2, self.cli_otro, 'clave-larga-b0001')
        r = self.client1.get('/api/app/cotizaciones/historial/')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual([x['id'] for x in r.data['resultados']], [propia.pk])
        self.assertEqual(self.client1.get(f'/api/app/cotizaciones/{ajena.pk}/detalle-app/').status_code, 404)
        self.assertEqual(self.client1.get('/api/app/cotizaciones/historial/?mes=mal').status_code, 400)

    def test_cotizar_idempotente_crea_una_oportunidad(self):
        cot = self.cot(self.v1, self.cli, 'clave-larga-a0003')
        r_url = f'/api/app/comercial/clientes/{self.cli.pk}/cotizar/'
        with patch('ventas_one.api_flujos.emitir_cotizacion', return_value=(cot, False)) as mock_emision:
            r = self.client1.post(r_url, {'clave_solicitud': cot.clave_solicitud,
                'zona': 'S', 'items': [], 'titulo_oportunidad': 'Tractor de prueba'}, format='json')
            self.assertEqual(r.status_code, 200, r.data)
            self.assertEqual(OportunidadComercial.objects.filter(cotizacion=cot).count(), 1)
            r2 = self.client1.post(r_url, {'clave_solicitud': cot.clave_solicitud,
                'zona': 'S', 'items': []}, format='json')
            self.assertEqual(r2.status_code, 200, r2.data)
            self.assertEqual(OportunidadComercial.objects.filter(cotizacion=cot).count(), 1)
            self.assertEqual(mock_emision.call_count, 2)

    def test_reintento_no_vincula_proforma_de_otro_cliente(self):
        cot = self.cot(self.v1, self.cli_otro, 'clave-larga-a0004')
        # El modelo se puede crear como fixture, aunque la clave del usuario sea el mismo.
        with patch('ventas_one.api_flujos.emitir_cotizacion', return_value=(cot, False)):
            r = self.client1.post(f'/api/app/comercial/clientes/{self.cli.pk}/cotizar/',
                {'clave_solicitud': cot.clave_solicitud, 'zona': 'S'}, format='json')
        self.assertEqual(r.status_code, 400, r.data)
        self.assertFalse(OportunidadComercial.objects.filter(cotizacion=cot).exists())

    def test_notificaciones_leer_y_privacidad(self):
        aviso = AvisoComercial.objects.create(titulo='Aviso de campana', contenido='Nuevo',
                                              publicado=True, creado_por=self.v1)
        AvisoComercial.objects.create(titulo='Borrador', contenido='No',
                                      publicado=False, creado_por=self.v1)
        r = self.client1.get('/api/app/comercial/notificaciones/')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data['no_leidas'], 1)
        self.assertEqual(len(r.data['resultados']), 1)
        self.assertEqual(self.client1.post(f'/api/app/comercial/notificaciones/{aviso.pk}/leer/').status_code, 200)
        self.assertEqual(self.client1.post(f'/api/app/comercial/notificaciones/{aviso.pk}/leer/').status_code, 200)
        self.assertEqual(LecturaAvisoVendedor.objects.filter(vendedor=self.v1, aviso=aviso).count(), 1)
        self.assertEqual(self.client1.get('/api/app/comercial/notificaciones/').data['no_leidas'], 0)
        self.assertEqual(self.client2.get('/api/app/comercial/notificaciones/').data['no_leidas'], 1)

    def test_perfil_ajustes_solo_cuenta_autenticada(self):
        r = self.client1.patch('/api/app/comercial/perfil-datos/',
            {'first_name': 'Carlos'}, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        self.v1.refresh_from_db()
        self.assertEqual(self.v1.first_name, 'Carlos')
        r = self.client1.patch('/api/app/comercial/perfil-datos/', {'is_staff': True}, format='json')
        self.assertEqual(r.status_code, 400, r.data)
        p = self.client1.patch('/api/app/comercial/preferencias/', {'avisos_internos': False}, format='json')
        self.assertEqual(p.status_code, 200, p.data)
        self.assertEqual(self.client1.get('/api/app/comercial/preferencias/').data['avisos_internos'], False)

    def test_resultados_serie_no_inventa_ventas(self):
        r = self.client1.get('/api/app/comercial/resultados/serie/?meses=3')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(len(r.data['meses']), 3)
        self.assertTrue(all(m['cierres'] == 0 for m in r.data['meses']))
        self.assertEqual(self.client1.get('/api/app/comercial/resultados/serie/?vendedor_id='+str(self.v2.pk)).status_code, 403)

    def test_stock_historial_sin_filtro_o_permiso(self):
        r = self.client1.get('/api/app/stock/movimientos/')
        self.assertEqual(r.status_code, 403, r.data)

    def test_recuperacion_confirmacion_revoca_token(self):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.http import urlsafe_base64_encode
        from django.utils.encoding import force_bytes
        uid = urlsafe_base64_encode(force_bytes(self.v1.pk))
        token = default_token_generator.make_token(self.v1)
        r = APIClient().post('/api/app/recuperacion/confirmar/',
            {'uid': uid, 'token': token, 'clave_nueva': 'NuevaClaveSegura#2026'}, format='json')
        self.assertEqual(r.status_code, 200, getattr(r, 'data', None))
        self.v1.refresh_from_db()
        self.assertTrue(self.v1.check_password('NuevaClaveSegura#2026'))
        self.assertEqual(self.client1.get('/api/app/comercial/preferencias/').status_code, 401)

@override_settings(ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'])
class CondicionesPdfTests(TestCase):
    def test_condiciones_se_persisten_en_snapshot_y_html(self):
        from unittest.mock import Mock
        from inventario.servicio_emision_cotizacion_app import construir_snapshot
        from inventario.html_cotizacion_app import generar_html_cotizacion
        emisor = Mock(referencia='E1', codigo='1', razon_social='Emisor de prueba SAC',
                      ruc='20123456789', datos_bancarios='', pie_documento='')
        emisor.full_clean.return_value = None
        principal = {'id': 10, 'nombre': 'Tractor', 'modelo': 'B123', 'marca': 'Kubota',
                     'categoria': 'Tractores', 'descripcion': '', 'especificaciones': [],
                     'precio': Decimal('1000.00'), 'version_precio': 1,
                     'tax_mode': 'excluded', 'emisor_ref': 'E1'}
        payload = {
            'cliente': {'nombre': 'Cliente SAC', 'documento': '20123456789'}, 'zona': 'S',
            'items': [{'producto_id': 10, 'version': 1, 'cantidad': 1}],
            'condiciones_comerciales': {'vigencia_dias': 15,
                                       'garantia': '12 meses', 'entrega': 'Segun coordinacion'},
        }
        with patch('inventario.servicio_emision_cotizacion_app._producto_precio', return_value=principal), \
             patch('inventario.servicio_emision_cotizacion_app.EmisorCotizacionApp.objects.get', return_value=emisor):
            snapshot = construir_snapshot(payload)
        self.assertEqual(snapshot['condiciones_comerciales']['vigencia_dias'], 15)
        self.assertEqual(snapshot['total'], '1000.00')
        html = generar_html_cotizacion(snapshot, numero='TEST-2026-001')
        self.assertIn('12 meses', html)
        self.assertIn('Segun coordinacion', html)
        self.assertIn('Vigencia de la oferta', html)
