"""Editor UX de imágenes y videos existentes, sin claves manuales."""
import json
import mimetypes
import os
import re
from pathlib import Path, PurePosixPath
from urllib.parse import quote, urlencode

from django import forms
from django.conf import settings
from django.contrib import admin, messages
from django.http import FileResponse, Http404, HttpResponse, StreamingHttpResponse
from django.shortcuts import redirect, render
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils import timezone

from .asset_models import ArchivoWeb

IMAGENES = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}
VIDEOS = {'.mp4', '.webm'}
TIPOS = IMAGENES | VIDEOS


def _raiz():
    return Path(settings.BASE_DIR).parent


def _ruta_valida(ruta):
    ruta = str(ruta or '')
    if (len(ruta) > 480 or not ruta.startswith(('/images/', '/videos/'))
            or ruta.startswith('//') or '\\' in ruta or '?' in ruta or '#' in ruta
            or '..' in PurePosixPath(ruta).parts):
        return False
    return PurePosixPath(ruta).suffix.lower() in TIPOS


def _archivo_fuente(ruta):
    if not _ruta_valida(ruta):
        return None
    candidato = (_raiz() / 'public' / ruta.lstrip('/')).resolve()
    publico = (_raiz() / 'public').resolve()
    if not candidato.is_relative_to(publico) or not candidato.is_file():
        return None
    return candidato


def _archivos_actuales():
    """Fuente de verdad: directorio public; manifiesto de apoyo para despliegues."""
    publico = _raiz() / 'public'
    resultados = set()
    if publico.is_dir():
        for folder in ('images', 'videos'):
            carpeta = publico / folder
            if carpeta.exists():
                for archivo in carpeta.rglob('*'):
                    if archivo.is_file() and archivo.suffix.lower() in TIPOS:
                        ruta = '/' + archivo.relative_to(publico).as_posix()
                        if _ruta_valida(ruta):
                            resultados.add(ruta)
    manifiesto = Path(__file__).with_name('visual_manifest.json')
    if manifiesto.is_file():
        try:
            extras = json.loads(manifiesto.read_text(encoding='utf-8'))
            for ruta in extras:
                if _ruta_valida(ruta):
                    resultados.add(ruta)
        except (ValueError, OSError):
            pass
    return sorted(resultados)


def _base_frontend():
    if settings.SETTINGS_MODULE.endswith('settings_inventario_test'):
        return os.environ.get('MORGILLO_EDITOR_FRONTEND_URL', 'http://localhost:3000').rstrip('/')
    return os.environ.get('MORGILLO_EDITOR_FRONTEND_URL', 'https://morgillo.pe').rstrip('/')


def _url_original(ruta):
    return _base_frontend() + quote(ruta, safe='/')


def _url_admin_original(ruta):
    """Admin previews are served by Django on the same origin as the CMS.

    A production backend without the Next public folder falls back to the
    public site URL. Never serves a local Windows file path to the browser.
    """
    if _archivo_fuente(ruta) is not None:
        return reverse('admin:webeditor_archivoweb_original') + '?' + urlencode({'ruta': ruta})
    return _url_original(ruta)


def _cabecera_valida(ruta):
    """Flag broken files (e.g. Git LFS pointers), not just broken URLs."""
    archivo = _archivo_fuente(ruta)
    if archivo is None:
        return None
    try:
        with archivo.open('rb') as stream:
            head = stream.read(16)
        ext = archivo.suffix.lower()
        if ext in ('.jpg', '.jpeg'):
            return head.startswith(b'\xff\xd8\xff')
        if ext == '.png':
            return head.startswith(b'\x89PNG\r\n\x1a\n')
        if ext == '.webp':
            return head[:4] == b'RIFF' and head[8:12] == b'WEBP'
        if ext == '.gif':
            return head.startswith((b'GIF87a', b'GIF89a'))
        if ext == '.mp4':
            return head[4:8] == b'ftyp'
        if ext == '.webm':
            return head.startswith(b'\x1aE\xdf\xa3')
    except OSError:
        pass
    return False


def _file_slice(stream, amount):
    """Stream one authenticated video range and close the file."""
    try:
        while amount:
            part = stream.read(min(1024 * 256, amount))
            if not part:
                break
            amount -= len(part)
            yield part
    finally:
        stream.close()


def _seccion(ruta):
    if ruta.startswith('/videos/kubota-') or ruta.startswith('/videos/kobelco-') or ruta.startswith('/videos/bull-'):
        return 'Inicio'
    if ruta.startswith('/images/company/'):
        return 'Empresa'
    if 'como-llegar' in ruta:
        return 'Contacto'
    if 'agriexpo' in ruta or 'expo' in ruta:
        return 'Eventos'
    if '/brands/' in ruta or '/marcas/' in ruta:
        return 'Marcas'
    if '/services/' in ruta or '/servicios/' in ruta:
        return 'Servicios'
    return 'Otros elementos'


def _titulo(ruta):
    nombre = PurePosixPath(ruta).stem.replace('-', ' ').replace('_', ' ').title()
    return nombre


def _revisar_archivo(file, video):
    if not file:
        return None
    extension = Path(file.name).suffix.lower()
    permitidas = VIDEOS if video else IMAGENES
    if extension not in permitidas:
        raise forms.ValidationError('Formato no admitido para este elemento.')
    limite = 150 * 1024 * 1024 if video else 15 * 1024 * 1024
    if file.size > limite:
        raise forms.ValidationError('El archivo supera el límite: 150 MB video / 15 MB imagen.')
    inicio = file.read(32)
    file.seek(0)
    if video:
        valido = (extension == '.mp4' and inicio[4:8] == b'ftyp') or (extension == '.webm' and inicio[:4] == b'\x1aE\xdf\xa3')
    else:
        valido = (
            (extension in ('.jpg', '.jpeg') and inicio[:3] == b'\xff\xd8\xff') or
            (extension == '.png' and inicio.startswith(b'\x89PNG\r\n\x1a\n')) or
            (extension == '.webp' and inicio[:4] == b'RIFF' and inicio[8:12] == b'WEBP') or
            (extension == '.gif' and inicio[:4] == b'GIF8')
        )
    if not valido:
        raise forms.ValidationError('El contenido no coincide con el formato del archivo.')
    return file


class CambiarArchivoForm(forms.Form):
    archivo = forms.FileField(label='Seleccionar reemplazo', required=False)

    def __init__(self, *args, tipo='imagen', **kwargs):
        super().__init__(*args, **kwargs)
        self._video = (tipo == 'video')
        self.fields['archivo'].widget.attrs['accept'] = ('.mp4,.webm' if self._video else '.jpg,.jpeg,.png,.webp,.gif')

    def clean_archivo(self):
        return _revisar_archivo(self.cleaned_data.get('archivo'), self._video)


@admin.register(ArchivoWeb)
class ArchivoWebAdmin(admin.ModelAdmin):
    change_list_template = 'admin/webeditor/asset_gallery.html'
    list_display = ('ruta_original', 'tipo', 'actualizado')
    search_fields = ('ruta_original',)

    def get_urls(self):
        urls = super().get_urls()
        personalizado = [
            path('original/', self.admin_site.admin_view(self.original), name='webeditor_archivoweb_original'),
            path('editar/', self.admin_site.admin_view(self.editar), name='webeditor_archivoweb_editar'),
            path('vista/<int:pk>/<str:variante>/', self.admin_site.admin_view(self.vista), name='webeditor_archivoweb_vista'),
        ]
        return personalizado + urls

    def changelist_view(self, request, extra_context=None):
        if not self.has_view_or_change_permission(request):
            return super().changelist_view(request, extra_context)
        q = request.GET.get('q', '').strip().lower()
        reemplazos = {x.ruta_original: x for x in ArchivoWeb.objects.all()}
        grupos = {}
        rutas = _archivos_actuales()
        for ruta in rutas:
            if q and q not in ruta.lower() and q not in _titulo(ruta).lower():
                continue
            registro = reemplazos.get(ruta)
            grupo = _seccion(ruta)
            grupos.setdefault(grupo, []).append({
                'ruta': ruta,
                'titulo': _titulo(ruta),
                'url_original': _url_admin_original(ruta),
                'url_actual': reverse('webeditor:archivo_visual', args=[registro.pk]) + '?v=' + str(int(registro.actualizado.timestamp())) if registro and registro.archivo_publicado else _url_admin_original(ruta),
                'tipo': 'video' if PurePosixPath(ruta).suffix.lower() in VIDEOS else 'imagen',
                'estado_original': _cabecera_valida(ruta),
                'publicado': bool(registro and registro.archivo_publicado),
                'borrador': bool(registro and registro.borrador and (not registro.archivo_publicado or registro.borrador.name != registro.archivo_publicado.name)),
                'editar': reverse('admin:webeditor_archivoweb_editar') + '?' + urlencode({'ruta': ruta}),
            })
        orden = ['Inicio', 'Empresa', 'Servicios', 'Contacto', 'Marcas', 'Eventos', 'Otros elementos']
        contexto = self.admin_site.each_context(request)
        contexto.update({
            'title': 'Editar web — Fotos y videos',
            'opts': self.model._meta,
            'grupos': [(nombre, grupos[nombre]) for nombre in orden if nombre in grupos],
            'cantidad': len(rutas),
            'q': request.GET.get('q', ''),
            'frontend_url': _base_frontend(),
        })
        return TemplateResponse(request, self.change_list_template, contexto)

    def original(self, request):
        """Read original source assets in the LOCAL CMS without depending on Next.

        The route is protected by Django admin auth and confined to public/images
        and public/videos. It does not edit the original source file.
        """
        if not self.has_view_or_change_permission(request):
            raise Http404()
        if request.method != 'GET':
            return HttpResponse(status=405)
        ruta = request.GET.get('ruta', '')
        archivo = _archivo_fuente(ruta)
        if archivo is None:
            raise Http404('El archivo no existe en public/images o public/videos.')
        tipo, _ = mimetypes.guess_type(archivo.name)
        if tipo not in {
                'image/jpeg', 'image/png', 'image/webp', 'image/gif',
                'video/mp4', 'video/webm'}:
            raise Http404('Formato original no admitido')
        try:
            tamano = archivo.stat().st_size
            stream = archivo.open('rb')
        except OSError:
            raise Http404('No se pudo leer el archivo original')

        intervalo = request.headers.get('Range', '') if tipo.startswith('video/') else ''
        if intervalo:
            m = re.fullmatch(r'bytes=(\d*)-(\d*)', intervalo.strip())
            if not m or (not m[1] and not m[2]):
                stream.close()
                resp = HttpResponse(status=416)
                resp['Content-Range'] = f'bytes */{tamano}'
                return resp
            inicio, fin = m.groups()
            desde = int(inicio) if inicio else max(0, tamano - int(fin))
            hasta = min(int(fin), tamano - 1) if inicio and fin else tamano - 1
            if desde >= tamano or hasta < desde:
                stream.close()
                resp = HttpResponse(status=416)
                resp['Content-Range'] = f'bytes */{tamano}'
                return resp
            stream.seek(desde)
            resp = StreamingHttpResponse(
                _file_slice(stream, hasta - desde + 1),
                status=206, content_type=tipo)
            resp['Content-Range'] = f'bytes {desde}-{hasta}/{tamano}'
            resp['Content-Length'] = str(hasta - desde + 1)
        else:
            resp = FileResponse(stream, content_type=tipo)
            resp['Content-Length'] = str(tamano)
        if tipo.startswith('video/'):
            resp['Accept-Ranges'] = 'bytes'
        resp['Cache-Control'] = 'private, no-store'
        resp['X-Content-Type-Options'] = 'nosniff'
        return resp

    def editar(self, request):
        if not self.has_change_permission(request) and not self.has_add_permission(request):
            raise Http404()
        ruta = request.GET.get('ruta', '')
        disponibles = set(_archivos_actuales())
        if ruta not in disponibles:
            raise Http404('El archivo no pertenece a la web detectada.')
        tipo = 'video' if PurePosixPath(ruta).suffix.lower() in VIDEOS else 'imagen'
        registro = ArchivoWeb.objects.filter(ruta_original=ruta).first()
        if request.method == 'POST':
            accion = request.POST.get('accion')
            formulario = CambiarArchivoForm(request.POST, request.FILES, tipo=tipo)
            if accion not in ('guardar', 'publicar', 'restaurar'):
                formulario.add_error(None, 'Acción no permitida.')
            elif formulario.is_valid():
                if not registro:
                    registro = ArchivoWeb(ruta_original=ruta, tipo=tipo)
                archivo = formulario.cleaned_data.get('archivo')
                if accion == 'restaurar':
                    if registro.pk:
                        registro.archivo_publicado = ''
                        registro.fecha_publicacion = None
                        registro.save()
                    messages.success(request, 'Se restauró el archivo original en la web.')
                else:
                    if archivo:
                        registro.borrador.save(archivo.name, archivo, save=False)
                    if accion == 'publicar':
                        if not registro.borrador:
                            formulario.add_error('archivo', 'Primero selecciona un reemplazo o guarda uno como borrador.')
                        else:
                            registro.archivo_publicado = registro.borrador.name
                            registro.fecha_publicacion = timezone.now()
                    if not formulario.errors:
                        registro.full_clean()
                        registro.save()
                        messages.success(request, 'Archivo publicado.' if accion == 'publicar' else 'Borrador guardado; la web aún no cambia.')
                if not formulario.errors:
                    return redirect(reverse('admin:webeditor_archivoweb_editar') + '?' + urlencode({'ruta': ruta}))
        else:
            formulario = CambiarArchivoForm(tipo=tipo)
        contexto = self.admin_site.each_context(request)
        contexto.update({
            'title': 'Editar ' + _titulo(ruta), 'opts': self.model._meta,
            'formulario': formulario, 'ruta': ruta,
            'titulo': _titulo(ruta), 'tipo': tipo,
            'original_url': _url_admin_original(ruta),
            'estado_original': _cabecera_valida(ruta),
            'publicada_url': reverse('admin:webeditor_archivoweb_vista', args=[registro.pk, 'publicado']) if registro and registro.archivo_publicado else '',
            'borrador_url': reverse('admin:webeditor_archivoweb_vista', args=[registro.pk, 'borrador']) if registro and registro.borrador else '',
            'galeria_url': reverse('admin:webeditor_archivoweb_changelist'),
        })
        return render(request, 'admin/webeditor/asset_editor.html', contexto)

    def vista(self, request, pk, variante):
        if not self.has_view_or_change_permission(request):
            raise Http404()
        item = ArchivoWeb.objects.filter(pk=pk).first()
        if not item or variante not in ('borrador', 'publicado'):
            raise Http404()
        archivo = item.borrador if variante == 'borrador' else item.archivo_publicado
        if not archivo:
            raise Http404()
        try:
            archivo_abierto = archivo.open('rb')
        except (ValueError, OSError):
            raise Http404()
        tipo, _ = mimetypes.guess_type(archivo.name)
        respuesta = FileResponse(archivo_abierto, content_type=tipo or 'application/octet-stream')
        respuesta['Cache-Control'] = 'private, no-store'
        respuesta['X-Content-Type-Options'] = 'nosniff'
        return respuesta
