import json,uuid
from django.test import TestCase,override_settings
from django.core.cache import cache
from .models import InteractionEvent
@override_settings(SECURE_SSL_REDIRECT=False, PUBLIC_FRONTEND_ORIGINS=['https://morgillo.pe'])
class MetricsTests(TestCase):
 def setUp(self):cache.clear()
 def payload(self):return dict(event_id=str(uuid.uuid4()),session=str(uuid.uuid4()),kind='whatsapp_click',path='/maquinaria/kubota-m108s/',area='ventas',source='link')
 def send(self,data,origin='https://morgillo.pe'):return self.client.post('/api/metrics/',json.dumps(data),content_type='text/plain',HTTP_ORIGIN=origin)
 def test_counts_and_deduplicates(self):
  data=self.payload()
  self.assertEqual(self.send(data).status_code,204)
  self.assertEqual(self.send(data).status_code,204)
  self.assertEqual(InteractionEvent.objects.count(),1)
 def test_rejects_foreign_origin(self):
  self.assertEqual(self.send(self.payload(),'https://other.test').status_code,403)
  self.assertEqual(InteractionEvent.objects.count(),0)
 def test_rejects_personal_data(self):
  data=self.payload();data['message']='private'
  self.assertEqual(self.send(data).status_code,400)
  data=self.payload();data['path']='/contacto/?phone=123'
  self.assertEqual(self.send(data).status_code,400)
 def test_preflight(self):
  r=self.client.options('/api/metrics/',HTTP_ORIGIN='https://morgillo.pe')
  self.assertEqual(r.status_code,204)
  self.assertEqual(r['Access-Control-Allow-Origin'],'https://morgillo.pe')

 def test_limit(self):
  for _ in range(120):self.send(self.payload())
  self.assertEqual(self.send(self.payload()).status_code,429)
 def test_admin_is_private(self):
  self.assertEqual(self.client.get('/admin/content/interactionevent/').status_code,302)
 def test_admin_summary(self):
  from django.contrib.auth import get_user_model
  user=get_user_model().objects.create_superuser(username='metrics-test',password='temporary-test-password')
  self.client.force_login(user)
  self.send(self.payload())
  response=self.client.get('/admin/content/interactionevent/')
  self.assertEqual(response.status_code,200)
  self.assertEqual(response.context_data['metric_clicks'],1)
