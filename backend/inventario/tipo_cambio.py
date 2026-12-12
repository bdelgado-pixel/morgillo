from decimal import Decimal

from django.conf import settings
from django.core.validators import (
    MinValueValidator,
    MaxValueValidator,
)
from django.db import models


class TipoCambioComercialApp(models.Model):
    codigo = models.CharField(
        max_length=7,
        default="USD_PEN",
        unique=True,
        editable=False,
    )

    soles_por_dolar = models.DecimalField(
        max_digits=7,
        decimal_places=4,
        validators=[
            MinValueValidator(Decimal("0.0001")),
            MaxValueValidator(Decimal("100.0000")),
        ],
    )

    version = models.PositiveIntegerField(default=1)

    actualizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Tipo de cambio comercial app"
        verbose_name_plural = "Tipos de cambio comerciales app"

    def __str__(self):
        return (
            f"USD/PEN {self.soles_por_dolar} "
            f"(version {self.version})"
        )