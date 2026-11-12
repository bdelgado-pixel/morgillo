from django.test import RequestFactory, SimpleTestCase, override_settings
from django.http import HttpResponse
from content.middleware import PublicContentCorsMiddleware


@override_settings(PUBLIC_FRONTEND_ORIGINS=['https://morgillo.pe'])
class PublicContentCorsTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.middleware = PublicContentCorsMiddleware(lambda request: HttpResponse('ok'))

    def test_public_campaigns_allow_only_configured_origin(self):
        response = self.middleware(self.factory.get('/api/campaigns/', HTTP_ORIGIN='https://morgillo.pe'))
        self.assertEqual(response['Access-Control-Allow-Origin'], 'https://morgillo.pe')
        self.assertIn('Origin', response['Vary'])
        self.assertNotIn('Access-Control-Allow-Credentials', response)

    def test_unknown_origins_are_not_allowed(self):
        response = self.middleware(self.factory.get('/api/content/', HTTP_ORIGIN='https://example.net'))
        self.assertNotIn('Access-Control-Allow-Origin', response)

    def test_private_routes_never_receive_cors(self):
        for path in ['/admin/', '/api/interesados/']:
            response = self.middleware(self.factory.get(path, HTTP_ORIGIN='https://morgillo.pe'))
            self.assertNotIn('Access-Control-Allow-Origin', response)

    def test_post_requests_are_not_allowed(self):
        response = self.middleware(self.factory.post('/api/content/', HTTP_ORIGIN='https://morgillo.pe'))
        self.assertNotIn('Access-Control-Allow-Origin', response)

    def test_preflight_only_allows_read_methods(self):
        response = self.middleware(self.factory.options('/api/campaigns/', HTTP_ORIGIN='https://morgillo.pe', HTTP_ACCESS_CONTROL_REQUEST_METHOD='GET'))
        self.assertEqual(response.status_code, 204)
        response = self.middleware(self.factory.options('/api/campaigns/', HTTP_ORIGIN='https://morgillo.pe', HTTP_ACCESS_CONTROL_REQUEST_METHOD='POST'))
        self.assertEqual(response.status_code, 405)
