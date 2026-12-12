from django.conf import settings
from django.db import models
from django.utils import timezone


class CotizacionApp(models.Model):
    ZONAS = [
        ("S", "Selva"),
        ("C", "Costa"),
    ]

    ESTADOS = [
        ("emitida", "Emitida"),
        ("anulada", "Anulada"),
    ]

    ORIGENES = [
        ("morgillo_one", "Morgillo One"),
        ("sistema_anterior", "Sistema anterior"),
    ]

    vendedor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="cotizaciones_app",
    )

    clave_solicitud = models.CharField(max_length=100)

    numero = models.CharField(
        max_length=64,
        unique=True,
        null=True,
        blank=True,
    )

    codigo_vendedor = models.CharField(
        max_length=10,
        blank=True,
    )

    cliente_nombre = models.CharField(max_length=180)

    cliente_documento = models.CharField(
        max_length=40,
        blank=True,
    )

    zona = models.CharField(
        max_length=1,
        choices=ZONAS,
    )

    empresa_codigo = models.CharField(
        max_length=10,
        blank=True,
    )

    moneda = models.CharField(
        max_length=3,
        default="USD",
    )

    total = models.DecimalField(
        max_digits=14,
        decimal_places=2,
    )

    estado = models.CharField(
        max_length=12,
        choices=ESTADOS,
        default="emitida",
    )

    # Copia de productos, importes, IGV,
    # empresa facturadora y condiciones emitidas.
    datos_emision = models.JSONField(default=dict)

    # Documento original generado en la emision.
    html_emitido = models.TextField(blank=True)

    pdf_emitido = models.FileField(
        upload_to="cotizaciones_app/%Y/%m/",
        blank=True,
    )

    origen = models.CharField(
        max_length=20,
        choices=ORIGENES,
        default="morgillo_one",
    )

    referencia_origen = models.CharField(
        max_length=100,
        blank=True,
    )

    fecha_emision = models.DateTimeField(
        default=timezone.now,
    )

    creado_en = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        ordering = ["-fecha_emision", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["vendedor", "clave_solicitud"],
                name="cotizacion_solicitud_unica",
            ),
            models.UniqueConstraint(
                fields=["origen", "referencia_origen"],
                condition=~models.Q(referencia_origen=""),
                name="cotizacion_origen_unico",
            ),
        ]
        permissions = [
            (
                "emitir_cotizacion_app",
                "Puede emitir cotizaciones",
            ),
            (
                "ver_todas_cotizaciones_app",
                "Puede consultar todas las cotizaciones",
            ),
        ]

    def __str__(self):
        return self.numero or f"Cotizacion #{self.pk}"