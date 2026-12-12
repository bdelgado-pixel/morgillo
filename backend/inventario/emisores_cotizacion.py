"""Relación segura entre referencia del precio por zona y el emisor numerado."""
from django.core.validators import RegexValidator
from django.db import models


class EmisorCotizacionApp(models.Model):
    CODIGOS = [(str(n), f'Empresa {n}') for n in range(1, 5)]
    referencia = models.SlugField(
        max_length=40, unique=True,
        help_text='Debe coincidir exactamente con emisor_ref de PrecioZonaApp (ej.: selva).',
    )
    codigo = models.CharField(max_length=1, choices=CODIGOS)
    razon_social = models.CharField(max_length=200)
    ruc = models.CharField(max_length=11, validators=[RegexValidator(r'^\d{11}$', 'RUC debe tener 11 dígitos.')])
    datos_bancarios = models.TextField(blank=True)
    pie_documento = models.TextField(blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Emisor de proformas Morgillo One'
        verbose_name_plural = 'Emisores de proformas Morgillo One'
        ordering = ['codigo']

    def __str__(self):
        return f'{self.codigo} · {self.razon_social}'
