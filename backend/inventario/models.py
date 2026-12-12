from django.db import models
from django.utils import timezone


class UnidadMaquinaria(models.Model):
    class Estado(models.TextChoices):
        DISPONIBLE = "disponible", "Disponible"
        RESERVADA = "reservada", "Reservada"
        MANTENIMIENTO = "mantenimiento", "Mantenimiento"
        VENDIDA = "vendida", "Vendida"
        INACTIVA = "inactiva", "Inactiva"
        EN_FERIA = "en_feria", "En feria"

    class Origen(models.TextChoices):
        COMPRA = "compra", "Compra"
        RECUPERADA = "recuperada", "Recuperada"
        OTRO = "otro", "Otro"

    producto = models.ForeignKey(
        "content.Product",
        on_delete=models.PROTECT,
        related_name="unidades_inventario"
    )

    sede = models.ForeignKey(
        "content.Branch",
        on_delete=models.PROTECT,
        related_name="unidades_inventario"
    )

    numero_serie = models.CharField(
        max_length=120,
        unique=True,
        null=True,
        blank=True
    )

    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.DISPONIBLE
    )

    origen = models.CharField(
        max_length=20,
        choices=Origen.choices,
        default=Origen.COMPRA
    )

    fecha_ingreso = models.DateField(
        default=timezone.localdate
    )

    observaciones = models.TextField(blank=True)

    aprobada_publicacion = models.BooleanField(
        default=False
    )

    feria_actual = models.CharField(max_length=160, blank=True)
    ubicacion_temporal = models.CharField(max_length=160, blank=True)
    fecha_retorno_prevista = models.DateField(null=True, blank=True)
    estado_antes_feria = models.CharField(max_length=20, blank=True)
    creado_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Unidad de maquinaria"
        verbose_name_plural = "Stock de maquinaria"
        ordering = ["-creado_at"]

    def save(self, *args, **kwargs):
        self.numero_serie = (
            self.numero_serie.strip() or None
            if self.numero_serie
            else None
        )
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.producto} - {self.estado}"

# Stock por cantidades para implementos del catalogo
from .implementos_models import StockImplemento, MovimientoImplemento


class MovimientoMaquinaria(models.Model):
    class Tipo(models.TextChoices):
        TRASLADO = "traslado", "Traslado entre sedes"
        FERIA = "feria", "Salida a feria"
        RETORNO = "retorno", "Retorno de feria"

    unidad = models.ForeignKey(
        UnidadMaquinaria, on_delete=models.PROTECT,
        related_name="historial_movimientos"
    )
    tipo = models.CharField(max_length=12, choices=Tipo.choices)
    sede_origen = models.ForeignKey(
        "content.Branch", on_delete=models.PROTECT,
        null=True, blank=True, related_name="+"
    )
    sede_destino = models.ForeignKey(
        "content.Branch", on_delete=models.PROTECT,
        null=True, blank=True, related_name="+"
    )
    feria = models.CharField(max_length=160, blank=True)
    ubicacion = models.CharField(max_length=160, blank=True)
    retorno_previsto = models.DateField(null=True, blank=True)
    responsable = models.CharField(max_length=150, blank=True)
    observaciones = models.TextField(blank=True)
    usuario = models.ForeignKey(
        "auth.User", on_delete=models.SET_NULL,
        null=True, blank=True
    )
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha", "-pk"]
        verbose_name = "Movimiento de maquinaria"
        verbose_name_plural = "Historial de maquinaria"

    def __str__(self):
        return f"{self.get_tipo_display()} - {self.unidad}"

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("El historial de movimientos no se puede editar.")
        super().save(*args, **kwargs)

from .reservas import ReservaMaquinaria, EventoReserva

from .auditoria import AuditoriaEvento

from .aprobaciones import SolicitudAjusteStock

from .precios import PrecioApp, SolicitudCambioPrecio

from .cotizaciones import CotizacionApp

from .numeracion import CodigoVendedorApp, CorrelativoProformaApp

from .precios_zona import PrecioZonaApp

from .tipo_cambio import TipoCambioComercialApp

from .tc_sunat import RegistroTipoCambioSunatApp

from .usuarios import CuentaVendedor, PerfilMorgillo

from .emisores_cotizacion import EmisorCotizacionApp
