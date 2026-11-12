"""CORS for public read-only content, never admin or the private leads endpoint."""
from django.conf import settings
from django.http import HttpResponse
from django.utils.cache import patch_vary_headers


class PublicContentCorsMiddleware:
    paths = {'/api/content/', '/api/campaigns/', '/api/locations/'}

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        origin = request.headers.get('Origin', '')
        allowed = (
            request.path in self.paths
            and origin in settings.PUBLIC_FRONTEND_ORIGINS
            and request.method in {'GET', 'HEAD', 'OPTIONS'}
        )
        if allowed and request.method == 'OPTIONS':
            if request.headers.get('Access-Control-Request-Method', '') not in {'GET', 'HEAD'}:
                return HttpResponse(status=405)
            response = HttpResponse(status=204)
            response['Access-Control-Allow-Methods'] = 'GET, HEAD, OPTIONS'
        else:
            response = self.get_response(request)
        if request.path in self.paths:
            patch_vary_headers(response, ['Origin'])
        if allowed:
            response['Access-Control-Allow-Origin'] = origin
        return response
