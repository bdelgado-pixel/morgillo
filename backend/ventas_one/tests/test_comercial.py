from datetime import date, timedelta
from decimal import Decimal
from django.contrib.auth.models import User, Group
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient
from inventario.cotizaciones import CotizacionApp
from ventas_one.models import ClienteComercial, OportunidadComercial, RegistroAuditoriaComercial


@override_settings(ALLOWED_HOSTS=['testserver','localhost','127.0.0.1'])
class ComercialApiTests(TestCase):
    def setUp(self):
        g, _ = Group.objects.get_or_create(name='Vendedor')
        adm, _ = Group.objects.get_or_create(name='Administrador_App')
        self.v1 = User.objects.create_user('test_vendedor_1', password='A-Test-12345')
        self.v2 = User.objects.create_user('test_vendedor_2', password='A-Test-12345')
        self.manager = User.objects.create_user('test_manager_one', password='A-Test-12345', is_staff=True)
        self.v1.groups.add(g)
        self.v2.groups.add(g)
        self.manager.groups.add(adm)
        self.c1 = self.cliente(self.v1)
        self.c2 = self.cliente(self.v2)
        self.cm = self.cliente(self.manager)

    def cliente(self, u):
        token, _ = Token.objects.get_or_create(user=u)
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Token ' + token.key)
        return c

    def crear_cliente(self, cliente, nombre):
        return cliente.post('/api/app/comercial/clientes/', {'nombre':nombre,'documento':''}, format='json')

    def test_sin_token_no_ingresa(self):
        self.assertIn(APIClient().get('/api/app/comercial/clientes/').status_code, (401,403))

    def test_cliente_y_privacidad_entre_vendedores(self):
        r = self.crear_cliente(self.c1, 'Agrícola Demo')
        self.assertEqual(r.status_code, 201, r.data)
        pk = r.data['id']
        self.assertEqual(self.c1.get(f'/api/app/comercial/clientes/{pk}/').status_code, 200)
        self.assertEqual(self.c2.get(f'/api/app/comercial/clientes/{pk}/').status_code, 404)
        self.assertEqual(self.c2.patch(f'/api/app/comercial/clientes/{pk}/', {'nombre':'Cambio'}, format='json').status_code, 404)
        self.assertEqual(RegistroAuditoriaComercial.objects.filter(entidad='cliente').count(), 1)

    def test_vendedor_no_puede_asignar_clientes_a_otros(self):
        r = self.c1.post('/api/app/comercial/clientes/',
            {'nombre':'No permitido','vendedor_id':self.v2.pk},format='json')
        self.assertEqual(r.status_code, 400, r.data)
        self.assertFalse(ClienteComercial.objects.filter(nombre='No permitido').exists())

    def test_una_oportunidad_no_puede_usar_cliente_ajeno(self):
        pk = self.crear_cliente(self.c2, 'Cliente privado').data['id']
        r = self.c1.post('/api/app/comercial/oportunidades/',
            {'cliente':pk,'titulo':'Oferta'}, format='json')
        self.assertEqual(r.status_code, 400, r.data)
        self.assertFalse(OportunidadComercial.objects.exists())

    def test_agenda_privada_y_completar(self):
        pk = self.crear_cliente(self.c1, 'Agenda').data['id']
        r = self.c1.post('/api/app/comercial/agenda/', {'cliente':pk,'tipo':'llamada',
            'descripcion':'Llamar', 'programada_para':(timezone.now()+timedelta(days=1)).isoformat()}, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        aid = r.data['id']
        self.assertEqual(self.c2.post(f'/api/app/comercial/agenda/{aid}/completar/').status_code, 404)
        self.assertEqual(self.c1.post(f'/api/app/comercial/agenda/{aid}/completar/').status_code, 200)
        self.assertEqual(self.c1.get('/api/app/comercial/agenda/?pendientes=1').data['total'], 0)

    def test_solo_admin_asigna_meta(self):
        payload = {'vendedor_id': self.v1.pk, 'mes':'2026-11', 'objetivo_usd':'45000.00'}
        self.assertEqual(self.c1.post('/api/app/comercial/metas/',payload,format='json').status_code, 403)
        r = self.cm.post('/api/app/comercial/metas/',payload,format='json')
        self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(self.c1.get('/api/app/comercial/metas/').data['total'], 1)
        self.assertEqual(self.c2.get('/api/app/comercial/metas/').data['total'], 0)

    def test_vendedor_no_confirma_cierres(self):
        pk = self.crear_cliente(self.c1,'Cliente Oferta').data['id']
        c = CotizacionApp.objects.create(vendedor=self.v1,clave_solicitud='prueba-unique-123456',
            cliente_nombre='Cliente Oferta',cliente_documento='',zona='S',empresa_codigo='1',
            moneda='USD',total=Decimal('500.00'), datos_emision={'test': True}, html_emitido='<p>prueba</p>')
        r=self.c1.post('/api/app/comercial/oportunidades/',
           {'cliente':pk,'titulo':'Cotización','cotizacion_id':c.pk,'marca':'Kubota'},format='json')
        self.assertEqual(r.status_code,201,r.data)
        opid = r.data['id']
        self.assertEqual(self.c1.post(f'/api/app/comercial/oportunidades/{opid}/solicitar-cierre/').status_code,200)
        self.assertEqual(self.c1.post(f'/api/app/comercial/oportunidades/{opid}/confirmar-cierre/').status_code,403)
        r = self.cm.post(f'/api/app/comercial/oportunidades/{opid}/confirmar-cierre/')
        self.assertEqual(r.status_code,200,r.data)
        self.assertEqual(r.data['monto_confirmado'],'500.00')
        self.assertEqual(self.c1.get('/api/app/comercial/resultados/?mes='+timezone.localdate().strftime('%Y-%m')).data['cierres_confirmados'],1)
        self.assertEqual(self.c2.get('/api/app/comercial/resultados/').data['cierres_confirmados'],0)

    def test_no_confirma_sin_proforma(self):
        pk = self.crear_cliente(self.c1,'Cliente sin PDF').data['id']
        opid=self.c1.post('/api/app/comercial/oportunidades/',{'cliente':pk,'titulo':'Oferta'},format='json').data['id']
        r=self.c1.post(f'/api/app/comercial/oportunidades/{opid}/solicitar-cierre/')
        self.assertEqual(r.status_code,409)

    def test_aviso_publico_para_vendedor(self):
        r=self.cm.post('/api/app/comercial/avisos/',{'titulo':'Nueva campaña',
           'contenido':'Informativo','categoria':'campana','publicado':True},format='json')
        self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(self.c1.get('/api/app/comercial/avisos/').data['total'], 1)
        self.assertEqual(self.c1.post('/api/app/comercial/avisos/', {'titulo':'Falso'},format='json').status_code,403)

    def test_cierre_ajeno_no_visible(self):
        pk = self.crear_cliente(self.c1,'Confidencial').data['id']
        opid = self.c1.post('/api/app/comercial/oportunidades/', {'cliente':pk,'titulo':'Negocio privado'},format='json').data['id']
        self.assertEqual(self.c2.get(f'/api/app/comercial/oportunidades/{opid}/').status_code,404)
        self.assertEqual(self.c2.post(f'/api/app/comercial/oportunidades/{opid}/perder/').status_code,404)

    def test_meta_no_es_venta_automatica(self):
        self.cm.post('/api/app/comercial/metas/',
            {'vendedor_id':self.v1.pk,'mes':timezone.localdate().strftime('%Y-%m'),
             'objetivo_usd':'10000.00'}, format='json')
        r=self.c1.get('/api/app/comercial/resultados/')
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.data['cierres_confirmados'],0)
        self.assertEqual(r.data['avance_meta_pct'],'0.00')
