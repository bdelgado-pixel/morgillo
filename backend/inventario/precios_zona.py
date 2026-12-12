from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class PrecioZonaApp(models.Model):
    ZONAS = [
        ("S", "Selva"),
        ("C", "Costa"),
    ]

    MONEDAS = [
        ("USD", "Dolares"),
        ("PEN", "Soles"),
    ]

    IGV = [
        ("included", "IGV incluido"),
        ("excluded", "IGV no incluido"),
        ("exempt", "Exonerado"),
    ]

    producto = models.ForeignKey(
        "content.Product",
        on_delete=models.PROTECT,
        related_name="precios_zona_app",
    )
    zona = models.CharField(max_length=1, choices=ZONAS)
    moneda = models.CharField(
        max_length=3, choices=MONEDAS, default="USD"
    )
    monto = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    tax_mode = models.CharField(
        max_length=10, choices=IGV, default="included"
    )
    emisor_ref = models.CharField(
        max_length=80, blank=True
    )
    revisado = models.BooleanField(default=False)
    version = models.PositiveIntegerField(default=1)
    actualizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["producto", "zona"],
                name="precio_app_producto_zona_unico",
            )
        ]

    def __str__(self):
        return f"{self.producto_id} - {self.zona}: {self.monto}"