"""Reemplazos visuales de archivos existentes en la web.

Los archivos del frontend NO se sobrescriben. Se conserva el original
como respaldo y los borradores no se sirven por la API pública.
"""
from pathlib import PurePosixPath
import uuid
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

_IMAGE = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}
_VIDEO = {'.mp4', '.webm'}


def archivo_visual_path(instance, filename):
    extension = PurePosixPath(filename).suffix.lower()
    return f'editor_web/{uuid.uuid4().hex}{extension}'


class ArchivoWeb(models.Model):
    TIPOS = [('imagen', 'Imagen'), ('video', 'Video')]
    ruta_original = models.CharField('Ruta original de la web', max_length=480, unique=True)
    tipo = models.CharField('Tipo', max_length=7, choices=TIPOS)
    borrador = models.FileField('Archivo nuevo (borrador)', upload_to=archivo_visual_path, blank=True)
    archivo_publicado = models.FileField('Archivo publicado', upload_to=archivo_visual_path, blank=True)
    actualizado = models.DateTimeField(auto_now=True)
    fecha_publicacion = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'archivo visual de la web'
        verbose_name_plural = 'Archivos visuales de la web'
        ordering = ('ruta_original',)

    def __str__(self):
        return self.ruta_original

    def clean(self):
        super().clean()
        ruta = self.ruta_original or ''
        if (not ruta.startswith(('/images/', '/videos/'))
                or ruta.startswith('//')
                or '\\' in ruta
                or '..' in PurePosixPath(ruta).parts
                or '?' in ruta or '#' in ruta):
            raise ValidationError({'ruta_original': 'Ruta de archivo no permitida.'})
        ext = PurePosixPath(ruta).suffix.lower()
        if (ext not in _IMAGE | _VIDEO
                or (self.tipo == 'imagen' and ext not in _IMAGE)
                or (self.tipo == 'video' and ext not in _VIDEO)):
            raise ValidationError({'tipo': 'El tipo no corresponde al archivo original.'})
