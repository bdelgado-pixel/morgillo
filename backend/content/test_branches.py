from decimal import Decimal
from importlib import import_module
from types import SimpleNamespace
from django.apps import apps
from django.contrib.auth.models import Group, Permission, User
from django.core.exceptions import ValidationError
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from .models import Branch, SiteSettings


class BranchTests(TestCase):
    def setUp(self):
        Branch.objects.all().delete()
        SiteSettings.objects.create(pk=1, phone='994974243', office='976080995', service='942420214', whatsapp='51994974243', address='Dirección general', hours='Horario general')

    def branch(self, **kwargs):
        values = dict(slug='nueva-sede', name='Nueva sede', region='San Martín', address='Dirección confirmada', latitude=Decimal('-6.5'), longitude=Decimal('-76.3'))
        values.update(kwargs)
        return Branch.objects.create(**values)

    def test_both_public_payloads_follow_order_and_hide_drafts(self):
        self.branch(slug='segunda', name='Segunda', position=20)
        self.branch(slug='primera', name='Primera', position=1)
        self.branch(slug='oculta', name='No publicar', published=False, position=0)
        locations = self.client.get('/api/locations/').json()['locations']
        self.assertEqual([b['id'] for b in locations], ['primera','segunda'])
        self.assertEqual(self.client.get('/api/content/').json()['locations'], locations)
        self.assertNotIn('published', locations[0])
        self.assertNotIn('position', locations[0])

    def test_edit_delete_and_empty_list_are_real_changes(self):
        branch = self.branch()
        branch.name = 'Nombre editado'; branch.save()
        self.assertEqual(self.client.get('/api/locations/').json()['locations'][0]['nombre'], 'Nombre editado')
        branch.published = False; branch.save()
        self.assertEqual(self.client.get('/api/locations/').json()['locations'], [])
        branch.delete()
        self.assertEqual(self.client.get('/api/content/').json()['locations'], [])

    def test_locations_without_a_confirmed_address_or_coordinates_stay_empty(self):
        self.branch(kind='construccion', address='', latitude=None, longitude=None)
        payload = self.client.get('/api/locations/').json()['locations'][0]
        self.assertIsNone(payload['coordinates'])
        self.assertEqual(payload['direccion'], '')
        self.assertIn('no-store', self.client.get('/api/locations/')['Cache-Control'])

    def test_validation_rejects_incomplete_coordinates_invalid_phone_and_multiple_principals(self):
        self.branch(kind='principal')
        for changes in [dict(latitude=Decimal('-6.5'),longitude=None),dict(latitude=Decimal('-80')),dict(longitude=Decimal('-10')),dict(phone='not-a-phone'),dict(kind='principal')]:
            branch=Branch(slug='other',name='Otra',region='Perú',**changes)
            with self.assertRaises(ValidationError): branch.full_clean()

    def test_api_is_read_only_and_admin_requires_permission_and_csrf(self):
        self.assertEqual(self.client.post('/api/locations/',{}).status_code,405)
        self.assertEqual(self.client.get(reverse('admin:content_branch_add')).status_code,302)
        user=User.objects.create_user('sin-permiso',password='qa-password',is_staff=True)
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse('admin:content_branch_add')).status_code,403)
        admin=User.objects.create_superuser('qa-branches','qa@example.test','qa-temporary-password')
        client=Client(enforce_csrf_checks=True);client.force_login(admin)
        self.assertEqual(client.post(reverse('admin:content_branch_add'),{}).status_code,403)

    def test_editor_can_add_edit_hide_and_delete_from_admin(self):
        user=User.objects.create_user('editor-sedes',password='qa-password',is_staff=True)
        user.user_permissions.set(Permission.objects.filter(content_type__app_label='content',content_type__model='branch'))
        self.client.force_login(user)
        fields=dict(slug='editor',name='Sede del editor',region='San Martín',kind='sucursal',address='Dirección confirmada',latitude='-6.500000',longitude='-76.300000',position='4',published='on',_save='Guardar')
        response=self.client.post(reverse('admin:content_branch_add'),fields)
        self.assertEqual(response.status_code,302, response.context and response.context.get('adminform'))
        branch=Branch.objects.get(slug='editor')
        fields.update(name='Nombre cambiado'); fields.pop('published')
        self.assertEqual(self.client.post(reverse('admin:content_branch_change',args=[branch.pk]),fields).status_code,302)
        branch.refresh_from_db();self.assertEqual(branch.name,'Nombre cambiado');self.assertFalse(branch.published)
        self.assertEqual(self.client.get('/api/locations/').json()['locations'],[])
        self.assertEqual(self.client.post(reverse('admin:content_branch_delete',args=[branch.pk]),{'post':'yes'}).status_code,302)
        self.assertFalse(Branch.objects.filter(pk=branch.pk).exists())

    def test_seed_preserves_confirmed_sites_and_existing_admin_edits_and_editor_access(self):
        group=Group.objects.create(name='Editores de contenido')
        migration=import_module('content.migrations.0007_initial_branches')
        editor=SimpleNamespace(connection=SimpleNamespace(alias='default'))
        migration.forward(apps,editor)
        self.assertEqual(Branch.objects.count(),11)
        self.assertEqual(Branch.objects.get(slug='tarapoto').address,'Dirección general')
        self.assertEqual(Branch.objects.get(slug='bellavista').region,'San Martín')
        self.assertEqual(Branch.objects.get(slug='lima').address,'')
        Branch.objects.filter(slug='trujillo').update(address='Editado por gerencia')
        migration.forward(apps,editor)
        self.assertEqual(Branch.objects.get(slug='trujillo').address,'Editado por gerencia')
        self.assertEqual(group.permissions.filter(content_type__model='branch').count(),4)

    @override_settings(PUBLIC_FRONTEND_ORIGINS=['https://morgillo.pe'])
    def test_cors_allows_only_the_configured_public_frontend(self):
        allowed=self.client.get('/api/locations/',HTTP_ORIGIN='https://morgillo.pe')
        self.assertEqual(allowed['Access-Control-Allow-Origin'],'https://morgillo.pe')
        self.assertNotIn('Access-Control-Allow-Credentials',allowed)
        self.assertNotIn('Access-Control-Allow-Origin',self.client.get('/api/locations/',HTTP_ORIGIN='https://other.example'))
