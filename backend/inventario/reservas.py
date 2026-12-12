from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models, transaction
from django.db.models import Q
from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.utils import timezone

from .models import UnidadMaquinaria


class ReservaMaquinaria(models.Model):
    class Estado(models.TextChoices):
        ACTIVA = "activa", "Activa"
        VENDIDA = "vendida", "Venta concretada"
        VENCIDA = "vencida", "Vencida"
        CANCELADA = "cancelada", "Cancelada"

    unidad = models.ForeignKey(
        UnidadMaquinaria, on_delete=models.PROTECT,
        related_name="reservas",
    )
    cliente = models.CharField(max_length=180)
    asesor = models.CharField(max_length=150)
    plazo_dias = models.PositiveIntegerField(
        "Duracion total en dias",
        validators=[MinValueValidator(1), MaxValueValidator(365)],
    )
    fecha_inicio = models.DateTimeField(default=timezone.now, editable=False)
    fecha_vencimiento = models.DateTimeField(editable=False)
    fecha_cierre = models.DateTimeField(null=True, blank=True, editable=False)
    estado = models.CharField(
        max_length=15, choices=Estado.choices,
        default=Estado.ACTIVA, editable=False,
    )
    observaciones = models.TextField(blank=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, editable=False,
    )

    class Meta:
        verbose_name = "Reserva de maquinaria"
        verbose_name_plural = "Reservas de maquinaria"
        ordering = ["-fecha_inicio"]
        constraints = [
            models.UniqueConstraint(
                fields=["unidad"],
                condition=Q(estado="activa"),
                name="una_reserva_activa_por_maquina",
            )
        ]

    def __str__(self):
        return f"{self.unidad} - {self.cliente}"

    def save(self, *args, **kwargs):
        if self._state.adding:
            if not 1 <= self.plazo_dias <= 365:
                raise ValidationError("El plazo debe estar entre 1 y 365 dias.")

            self.fecha_inicio = timezone.now()
            self.fecha_vencimiento = (
                self.fecha_inicio + timedelta(days=self.plazo_dias)
            )
            self.estado = self.Estado.ACTIVA

            with transaction.atomic():
                actualizado = UnidadMaquinaria.objects.filter(
                    pk=self.unidad_id, estado="disponible"
                ).update(estado="reservada")

                if actualizado != 1:
                    raise ValidationError(
                        "Esta maquinaria ya no esta disponible."
                    )

                super().save(*args, **kwargs)
                EventoReserva.objects.create(
                    reserva=self, tipo="creada",
                    usuario=self.creado_por,
                    detalle=f"Reserva por {self.plazo_dias} dias.",
                )
            return

        anterior = type(self).objects.get(pk=self.pk)

        if self.plazo_dias != anterior.plazo_dias:
            ahora = timezone.now()
            if anterior.estado != self.Estado.ACTIVA:
                raise ValidationError("La reserva ya fue cerrada.")
            if anterior.fecha_vencimiento <= ahora:
                raise ValidationError("La reserva ya vencio.")
            if self.plazo_dias <= anterior.plazo_dias:
                raise ValidationError(
                    "La nueva duracion debe ser mayor a la anterior."
                )

            nueva_fecha = anterior.fecha_inicio + timedelta(
                days=self.plazo_dias
            )
            if nueva_fecha <= ahora:
                raise ValidationError("La nueva fecha ya paso.")

            self.fecha_vencimiento = nueva_fecha
            with transaction.atomic():
                super().save(*args, **kwargs)
                EventoReserva.objects.create(
                    reserva=self, tipo="ampliada",
                    usuario=self.creado_por,
                    detalle=f"Plazo ampliado a {self.plazo_dias} dias.",
                )
            return

        super().save(*args, **kwargs)


class EventoReserva(models.Model):
    reserva = models.ForeignKey(
        ReservaMaquinaria, on_delete=models.CASCADE,
        related_name="historial",
    )
    tipo = models.CharField(max_length=20)
    fecha = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL,
    )
    detalle = models.TextField(blank=True)

    class Meta:
        verbose_name = "Evento de reserva"
        verbose_name_plural = "Historial de reservas"
        ordering = ["-fecha"]


@receiver(pre_save, sender=UnidadMaquinaria)
def proteger_maquina_reservada(sender, instance, **kwargs):
    if not instance.pk:
        return

    estado_anterior = sender.objects.filter(
        pk=instance.pk
    ).values_list("estado", flat=True).first()

    if estado_anterior == "reservada" and instance.estado != "reservada":
        if ReservaMaquinaria.objects.filter(
            unidad_id=instance.pk, estado="activa"
        ).exists():
            raise ValidationError(
                "Esta maquinaria tiene una reserva activa. "
                "Cierra la reserva antes de cambiar su estado."
            )