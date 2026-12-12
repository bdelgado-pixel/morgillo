from django.db import models
from django.core.validators import FileExtensionValidator
from django.core.exceptions import ValidationError


def validar_video(archivo):
    if archivo.size > 150 * 1024 * 1024:
        raise ValidationError("El video supera los 150 MB.")


class ContenidoPagina(models.Model):

    PAGINAS = [
        ("inicio", "Inicio"),
        ("empresa", "Empresa"),
        ("maquinaria", "Maquinaria"),
        ("marcas", "Marcas"),
        ("servicios", "Servicios"),
        ("contacto", "Contacto"),
        ("eventos", "Eventos"),
        ("otras", "Otras secciones"),
    ]

    pagina = models.CharField(
        max_length=30,
        choices=PAGINAS
    )

    clave = models.SlugField(
        max_length=120,
        unique=True,
        help_text="Ejemplo: inicio-video-kubota"
    )

    nombre = models.CharField(
        "Nombre de la seccion",
        max_length=150
    )

    titulo = models.CharField(
        max_length=250,
        blank=True
    )

    subtitulo = models.CharField(
        max_length=250,
        blank=True
    )

    texto = models.TextField(blank=True)

    imagen = models.ForeignKey(
        "content.MediaAsset",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        limit_choices_to={"kind": "image"},
        related_name="secciones_web"
    )

    miniatura = models.ForeignKey(
        "content.MediaAsset",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        limit_choices_to={"kind": "image"},
        related_name="miniaturas_web"
    )

    video_archivo = models.FileField(
        upload_to="videos_web/%Y/%m/",
        blank=True,
        validators=[
            FileExtensionValidator(["mp4", "webm"]),
            validar_video,
        ]
    )

    video_ruta = models.CharField(
        max_length=500,
        blank=True,
        help_text="Opcional: ruta actual /videos/archivo.mp4"
    )

    boton_texto = models.CharField(
        max_length=100,
        blank=True
    )

    boton_enlace = models.CharField(
        max_length=500,
        blank=True
    )

    publicado = models.BooleanField(default=False)

    orden = models.PositiveIntegerField(default=0)

    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Contenido de pagina"
        verbose_name_plural = "Contenido de paginas"
        ordering = ["pagina", "orden", "nombre"]

    def __str__(self):
        return f"{self.get_pagina_display()} - {self.nombre}"

# Editor visual de archivos ya presentes en la web
from .asset_models import ArchivoWeb
