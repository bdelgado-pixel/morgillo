"""Endpoints de solo lectura para contenido visual publicado por Morgillo CMS.

No modifica el catálogo ni las tablas multimedia existentes.
"""
import mimetypes
import os
import re
from urllib.parse import urlsplit

from django.conf import settings
from django.http import FileResponse, Http404, HttpResponse, JsonResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils.cache import patch_vary_headers
from django.views.decorators.http import require_GET

from .models import ContenidoPagina

# No usar CORS '*' en endpoints del CMS. Orígenes locales de desarrollo y web pública.
_ORIGENES_PUBLICOS = {
    'http://localhost:3000',
    'http://127.0.0.1:3000',
    'http://localhost:3200',
    'http://127.0.0.1:3200',
    'https://morgillo.pe',
    'https://www.morgillo.pe',
}
_ORIGENES_PUBLICOS.update(
    origin.strip().rstrip('/')
    for origin in os.environ.get('MORGILLO_PUBLIC_ORIGINS', '').split(',')
    if origin.strip()
)


def _publicar_cors(request, response):
    origin = request.headers.get('Origin', '')
    if origin in _ORIGENES_PUBLICOS:
        response['Access-Control-Allow-Origin'] = origin
    patch_vary_headers(response, ('Origin',))
    response['Cache-Control'] = 'no-store'
    return response


def _url_video_existente(ruta):
    """Acepta solo enlaces HTTPS o rutas absolutas del frontend; nunca javascript:."""
    ruta = (ruta or '').strip()
    if ruta.startswith('/') and not ruta.startswith('//') and '\\' not in ruta:
        return ruta
    if ruta.startswith('https://'):
        parsed = urlsplit(ruta)
        if parsed.hostname:
            return ruta
    return ''


@require_GET
def paginas(request):
    """API de los campos editables de la web (independiente del HTML estático)."""
    pagina = request.GET.get('pagina', '').strip()
    qs = ContenidoPagina.objects.filter(publicado=True).select_related('imagen', 'miniatura')
    if pagina:
        validas = {clave for clave, _ in ContenidoPagina.PAGINAS}
        if pagina not in validas:
            return _publicar_cors(request, JsonResponse({'items': []}))
        qs = qs.filter(pagina=pagina)

    items = []
    for item in qs.order_by('pagina', 'orden', 'clave'):
        imagen = (request.build_absolute_uri(f'/api/media/{item.imagen_id}/')
                  if item.imagen_id else '')
        miniatura = (request.build_absolute_uri(f'/api/media/{item.miniatura_id}/')
                     if item.miniatura_id else imagen)
        video = (request.build_absolute_uri(reverse('webeditor:video', args=[item.clave]))
                 if item.video_archivo else _url_video_existente(item.video_ruta))
        items.append({
            'pagina': item.pagina,
            'clave': item.clave,
            'nombre': item.nombre,
            'titulo': item.titulo,
            'subtitulo': item.subtitulo,
            'texto': item.texto,
            'imagenUrl': imagen,
            'miniaturaUrl': miniatura,
            'videoUrl': video,
            'botonTexto': item.boton_texto,
            'botonEnlace': item.boton_enlace,
            'orden': item.orden,
        })
    return _publicar_cors(request, JsonResponse({'items': items}, json_dumps_params={'ensure_ascii': False}))


def _iterar_rango(archivo, restante, tamano_bloque=64 * 1024):
    try:
        while restante > 0:
            bloque = archivo.read(min(tamano_bloque, restante))
            if not bloque:
                break
            restante -= len(bloque)
            yield bloque
    finally:
        archivo.close()


@require_GET
def video(request, clave):
    """Sirve videos subidos al CMS; admite peticiones Range (adelantar reproducción)."""
    entrada = get_object_or_404(ContenidoPagina, clave=clave, publicado=True)
    if not entrada.video_archivo:
        raise Http404('No hay un video publicado para esta sección.')
    try:
        archivo = entrada.video_archivo.open('rb')
        tamano = entrada.video_archivo.size
    except (FileNotFoundError, OSError, ValueError):
        raise Http404('El archivo de video no está disponible.')

    mime, _ = mimetypes.guess_type(entrada.video_archivo.name)
    if mime not in {'video/mp4', 'video/webm'}:
        archivo.close()
        raise Http404('Formato de video no admitido.')

    rango = request.headers.get('Range', '')
    if rango:
        partes = re.fullmatch(r'bytes=(\d*)-(\d*)', rango.strip())
        if not partes or (not partes.group(1) and not partes.group(2)):
            archivo.close()
            respuesta = HttpResponse(status=416)
            respuesta['Content-Range'] = f'bytes */{tamano}'
            return respuesta

        primero, ultimo = partes.groups()
        if primero:
            inicio = int(primero)
            fin = min(int(ultimo), tamano - 1) if ultimo else tamano - 1
        else:
            longitud = int(ultimo)
            inicio, fin = max(0, tamano - longitud), tamano - 1
        if inicio >= tamano or inicio > fin:
            archivo.close()
            respuesta = HttpResponse(status=416)
            respuesta['Content-Range'] = f'bytes */{tamano}'
            return respuesta

        try:
            archivo.seek(inicio)
        except (AttributeError, OSError):
            archivo.close()
            raise Http404('El almacenamiento no permite reproducción por segmentos.')
        respuesta = StreamingHttpResponse(
            _iterar_rango(archivo, fin - inicio + 1), status=206, content_type=mime
        )
        respuesta['Content-Range'] = f'bytes {inicio}-{fin}/{tamano}'
        respuesta['Content-Length'] = str(fin - inicio + 1)
    else:
        respuesta = FileResponse(archivo, content_type=mime)
        respuesta['Content-Length'] = str(tamano)

    respuesta['Accept-Ranges'] = 'bytes'
    respuesta['Cache-Control'] = 'public, max-age=60'
    respuesta['X-Content-Type-Options'] = 'nosniff'
    return respuesta
