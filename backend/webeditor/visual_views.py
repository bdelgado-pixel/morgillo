"""Solo publica sustituciones confirmadas; no expone borradores ni originales locales."""
import mimetypes
import re
from django.http import FileResponse, Http404, HttpResponse, JsonResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_GET
from django.utils.cache import patch_vary_headers
from .asset_models import ArchivoWeb

_ALLOWED = {
    'http://localhost:3000', 'http://127.0.0.1:3000',
    'http://localhost:3001', 'http://127.0.0.1:3001',
    'http://localhost:3200', 'http://127.0.0.1:3200',
    'https://morgillo.pe', 'https://www.morgillo.pe',
}


def _cors(request, response):
    origin = request.headers.get('Origin')
    if origin in _ALLOWED:
        response['Access-Control-Allow-Origin'] = origin
    patch_vary_headers(response, ['Origin'])
    return response


@require_GET
def listado(request):
    rutas = {}
    for item in ArchivoWeb.objects.exclude(archivo_publicado='').only(
            'id', 'ruta_original', 'actualizado', 'archivo_publicado'):
        rutas[item.ruta_original] = request.build_absolute_uri(
            reverse('webeditor:archivo_visual', args=[item.pk])
        ) + '?v=' + str(int(item.actualizado.timestamp()))
    response = JsonResponse({'reemplazos': rutas}, json_dumps_params={'ensure_ascii': False})
    response['Cache-Control'] = 'no-store'
    return _cors(request, response)


def _chunks(file, remain):
    try:
        while remain > 0:
            chunk = file.read(min(65536, remain))
            if not chunk:
                break
            remain -= len(chunk)
            yield chunk
    finally:
        file.close()


@require_GET
def publicado(request, pk):
    item = get_object_or_404(ArchivoWeb, pk=pk)
    if not item.archivo_publicado:
        raise Http404('Archivo no publicado')
    try:
        file = item.archivo_publicado.open('rb')
        size = item.archivo_publicado.size
    except (OSError, ValueError):
        raise Http404('Archivo no disponible')
    mime, _ = mimetypes.guess_type(item.archivo_publicado.name)
    mime = mime or 'application/octet-stream'
    allowed = {'image/jpeg', 'image/png', 'image/webp', 'image/gif', 'video/mp4', 'video/webm'}
    if mime not in allowed:
        file.close()
        raise Http404('Formato no permitido')
    range_value = request.headers.get('Range', '') if item.tipo == 'video' else ''
    if range_value:
        match = re.fullmatch(r'bytes=(\d*)-(\d*)', range_value.strip())
        if not match or (not match[1] and not match[2]):
            file.close()
            response = HttpResponse(status=416)
            response['Content-Range'] = f'bytes */{size}'
            return response
        a, b = match.groups()
        start = int(a) if a else max(0, size - int(b))
        end = min(int(b), size - 1) if a and b else size - 1
        if start >= size or end < start:
            file.close()
            response = HttpResponse(status=416)
            response['Content-Range'] = f'bytes */{size}'
            return response
        try:
            file.seek(start)
        except (OSError, AttributeError):
            file.close()
            raise Http404('Almacenamiento no admite lectura parcial')
        response = StreamingHttpResponse(_chunks(file, end - start + 1), status=206, content_type=mime)
        response['Content-Range'] = f'bytes {start}-{end}/{size}'
        response['Content-Length'] = str(end - start + 1)
    else:
        response = FileResponse(file, content_type=mime)
        response['Content-Length'] = str(size)
    response['Accept-Ranges'] = 'bytes' if item.tipo == 'video' else 'none'
    response['Cache-Control'] = 'public, max-age=60'
    response['X-Content-Type-Options'] = 'nosniff'
    response['Cross-Origin-Resource-Policy'] = 'cross-origin'
    return _cors(request, response)
