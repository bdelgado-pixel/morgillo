from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


MONEDAS = [
    ("USD", "Dolares"),
    ("PEN", "Soles"),
]


class PrecioApp(models.Model):
    producto = models.OneToOneField(
        "content.Product",
        on_delete=models.PROTECT,
        related_name="precio_app",
    )
    moneda = models.CharField(
        max_length=3, choices=MONEDAS, default="USD"
    )
    monto = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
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
        verbose_name = "Precio comercial de app"
        verbose_name_plural = "Precios comerciales de app"
        permissions = [
            (
                "gestionar_precio_app",
                "Puede modificar precios comerciales",
            ),
            (
                "consultar_precio_app",
                "Puede consultar precios comerciales",
            ),
        ]

    def __str__(self):
        return f"{self.producto_id}: {self.moneda} {self.monto}"


class SolicitudCambioPrecio(models.Model):
    ESTADOS = [
        ("pendiente", "Pendiente"),
        ("aprobada", "Aprobada"),
        ("rechazada", "Rechazada"),
    ]

    producto = models.ForeignKey(
        "content.Product",
        on_delete=models.PROTECT,
        related_name="solicitudes_precio_app",
    )
    moneda_anterior = models.CharField(max_length=3)
    monto_anterior = models.DecimalField(
        max_digits=14, decimal_places=2
    )
    version_anterior = models.PositiveIntegerField()
    moneda_nueva = models.CharField(
        max_length=3, choices=MONEDAS
    )
    monto_nuevo = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    motivo = models.TextField()
    estado = models.CharField(
        max_length=12,
        choices=ESTADOS,
        default="pendiente",
    )
    solicitado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="precios_solicitados",
    )
    revisado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="precios_revisados",
        null=True,
        blank=True,
    )
    observacion_revision = models.TextField(blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    revisado_en = models.DateTimeField(
        null=True, blank=True
    )

    class Meta:
        ordering = ["-creado_en"]
        constraints = [
            models.UniqueConstraint(
                fields=["producto"],
                condition=models.Q(estado="pendiente"),
                name="precio_pendiente_unico_producto",
            ),
        ]

    def __str__(self):
        return f"Cambio de precio #{self.pk}: {self.estado}"