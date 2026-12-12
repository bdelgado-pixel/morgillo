from django.conf import settings
from django.db import models


class AuditoriaEvento(models.Model):
    class Accion(models.TextChoices):
        PRECIO = "PRECIO", "Cambio de precio"
        STOCK = "STOCK", "Ajuste de stock"
        APROBACION = "APROBACION", "Aprobacion"
        TRASLADO = "TRASLADO", "Traslado"
        RESERVA = "RESERVA", "Reserva"
        COTIZACION = "COTIZACION", "Cotizacion"
        USUARIO = "USUARIO", "Gestion de usuario"

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="eventos_auditoria",
    )
    actor_usuario = models.CharField(max_length=150)
    accion = models.CharField(max_length=20, choices=Accion.choices)
    entidad = models.CharField(max_length=100)
    objeto_id = models.CharField(max_length=100)
    sede = models.CharField(max_length=150, blank=True)
    valor_anterior = models.JSONField(default=dict)
    valor_nuevo = models.JSONField(default=dict)
    motivo = models.TextField()
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-fecha"]
        verbose_name = "Evento de auditoria"
        verbose_name_plural = "Eventos de auditoria"
        indexes = [
            models.Index(fields=["entidad", "objeto_id", "fecha"]),
        ]

    def __str__(self):
        return f"{self.actor_usuario} - {self.accion} - {self.fecha}"