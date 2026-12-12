from django.conf import settings
from django.db import models


class SolicitudAjusteStock(models.Model):

    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        APROBADA = "aprobada", "Aprobada"
        RECHAZADA = "rechazada", "Rechazada"

    stock = models.ForeignKey(
        "inventario.StockImplemento",
        on_delete=models.PROTECT,
        related_name="solicitudes_ajuste",
    )

    cantidad_anterior = models.PositiveIntegerField()
    cantidad_solicitada = models.PositiveIntegerField()

    motivo = models.TextField()

    estado = models.CharField(
        max_length=12,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
        db_index=True,
    )

    solicitado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="ajustes_solicitados",
    )

    aprobado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="ajustes_revisados",
    )

    observacion_revision = models.TextField(blank=True)
    creado_at = models.DateTimeField(auto_now_add=True)
    revisado_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-creado_at"]
        verbose_name = "Solicitud de ajuste de stock"
        verbose_name_plural = "Solicitudes de ajuste de stock"

        permissions = [
            (
                "aprobar_ajuste_stock",
                "Puede aprobar o rechazar ajustes de stock",
            ),
        ]

        constraints = [
            models.UniqueConstraint(
                fields=["stock"],
                condition=models.Q(estado="pendiente"),
                name="ajuste_pendiente_unico_por_stock",
            ),
        ]

    def __str__(self):
        return (
            f"Ajuste #{self.pk} - "
            f"{self.get_estado_display()}"
        )