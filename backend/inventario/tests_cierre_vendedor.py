"""Tests de contratos privados: no dependen de datos de produccion."""
from django.contrib.auth.models import Group, Permission, User
from django.test import TestCase, override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient
from ventas_one.models import AvisoComercial


@override_settings(ALLOWED_HOSTS=['testserver','localhost','127.0.0.1'])
class CierreVendedorTests(TestCase):
    def setUp(self):
        grupo, _ = Group.objects.get_or_create(name='Vendedor')
        self.u = User.objects.create_user('seller_test_cierre', password='AntesClave#2026')
        self.u.groups.add(grupo)
        self.otro = User.objects.create_user('seller_sin_permiso', password='AntesClave#2026')
        self.otro.groups.add(grupo)
        token, _ = Token.objects.get_or_create(user=self.u)
        token_otro, _ = Token.objects.get_or_create(user=self.otro)
        self.c = APIClient()
        self.c.credentials(HTTP_AUTHORIZATION='Token ' + token.key)
        self.sin_perm = APIClient()
        self.sin_perm.credentials(HTTP_AUTHORIZATION='Token ' + token_otro.key)

    def permiso(self, codigo):
        p = Permission.objects.get(content_type__app_label='inventario', codename=codigo)
        self.u.user_permissions.add(p)
        self.u = User.objects.get(pk=self.u.pk)  # Limpiar cache de permisos.

    def test_stock_sin_token(self):
        self.assertIn(APIClient().get('/api/app/stock/').status_code, (401, 403))

    def test_stock_sin_permisos_403(self):
        self.assertEqual(self.sin_perm.get('/api/app/stock/').status_code, 403)

    def test_stock_por_sede_y_respuesta_compatible(self):
        self.permiso('view_stockimplemento')
        r = self.c.get('/api/app/stock/')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertIn('maquinaria', r.data)
        self.assertIn('implementos', r.data)
        self.assertEqual(self.c.get('/api/app/stock/?sede_id=mal').status_code, 400)
        self.assertEqual(self.c.get('/api/app/stock/?mi_sede=1').status_code, 400)

    def test_actualidad_privada(self):
        self.assertIn(APIClient().get('/api/app/actualidad/').status_code, (401, 403))
        r = self.c.get('/api/app/actualidad/')
        self.assertEqual(r.status_code, 200, r.data)
        for campo in ('articulos', 'eventos', 'campanas', 'avisos'):
            self.assertIn(campo, r.data)
        self.assertEqual(self.c.get('/api/app/actualidad/?limit=999').status_code, 400)

    def test_avisos_solo_publicados(self):
        AvisoComercial.objects.create(titulo='Aprobado', contenido='Visible', publicado=True, creado_por=self.u)
        AvisoComercial.objects.create(titulo='Borrador', contenido='No visible', publicado=False, creado_por=self.u)
        r = self.c.get('/api/app/actualidad/')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual([a['titulo'] for a in r.data['avisos']], ['Aprobado'])

    def test_logout_revoca_token(self):
        self.assertEqual(self.c.post('/api/app/logout/').status_code, 200)
        self.assertIn(self.c.get('/api/app/actualidad/').status_code, (401, 403))

    def test_cambiar_clave_revoca_token(self):
        r = self.c.post('/api/app/cambiar-clave/', {
            'clave_actual':'AntesClave#2026', 'clave_nueva':'NuevaClave#2026MuySegura'
        }, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        self.u.refresh_from_db()
        self.assertTrue(self.u.check_password('NuevaClave#2026MuySegura'))
        self.assertIn(self.c.get('/api/app/actualidad/').status_code, (401, 403))

    def test_dashboard_muestra_cero_ventas_no_nulo(self):
        self.permiso('emitir_cotizacion_app')
        r = self.c.get('/api/app/dashboard-vendedor/')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data['ventas_cerradas'], 0)
        self.assertIsNone(r.data['meta_comercial'])
