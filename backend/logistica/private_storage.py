"""Archivos de trazabilidad fuera del MEDIA_ROOT publico.

En el hosting puede fijarse MORGILLO_PRIVATE_MEDIA_ROOT como ruta fuera
 del document root, en settings.py o mediante variable de entorno.
"""
import os
from pathlib import Path

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible


@deconstructible
class PrivateTrasladoStorage(FileSystemStorage):
    def __init__(self):
        folder = getattr(settings, "MORGILLO_PRIVATE_MEDIA_ROOT", None)
        folder = folder or os.getenv("MORGILLO_PRIVATE_MEDIA_ROOT")
        folder = folder or str(Path.home() / "morgillo_one_archivos_privados")
        super().__init__(location=str(folder), base_url=None)

    def url(self, name):
        raise ValueError("Archivos de logistica privados: descarga solo por API autenticada.")
