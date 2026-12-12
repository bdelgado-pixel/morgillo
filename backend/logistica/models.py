from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

from .private_storage import PrivateTrasladoStorage


class Traslado(models.Model):
    class Estado(models.TextChoices):
        SOLICITADO = "solicitado", "Solicitado"
        APROBADO = "aprobado", "Aprobado"
        TRANSITO = "en_transito", "En transito"
        RECIBIDO = "recibido", "Recibido"
        INCIDENCIA = "incidencia", "Con incidencia"
        CANCELADO = "cancelado", "Cancelado"

    class Destino(models.TextChoices):
        SEDE = "sede", "Sede Morgillo"
        FERIA = "feria", "Feria / exposicion"
        CLIENTE = "cliente", "Cliente"
        OBRA = "obra", "Obra / demostracion"
        TALLER = "taller", "Taller externo"
        ALMACEN = "almacen_externo", "Almacen externo"

    class GuiaEstado(models.TextChoices):
        SIN_GUIA = "sin_guia", "Sin guia"
        REGISTRADA = "registrada", "Registrada (sin verificar)"
        VERIFICADA = "verificada", "Aceptacion SUNAT verificada internamente"

    codigo = models.CharField(max_length=32, unique=True, null=True, blank=True)
    clave_solicitud = models.CharField(max_length=100)
    retorno_de = models.OneToOneField(
        "self", null=True, blank=True, on_delete=models.PROTECT,
        related_name="traslado_retorno",
    )
    sede_origen = models.ForeignKey(
        "content.Branch", null=True, blank=True, on_delete=models.PROTECT,
        related_name="logistica_salidas",
    )
    destino_tipo = models.CharField(max_length=20, choices=Destino.choices)
    sede_destino = models.ForeignKey(
        "content.Branch", null=True, blank=True, on_delete=models.PROTECT,
        related_name="logistica_entradas",
    )
    destino_nombre = models.CharField(max_length=180, blank=True)
    destino_direccion = models.CharField(max_length=300, blank=True)
    evento_nombre = models.CharField(max_length=180, blank=True)
    retorno_previsto = models.DateField(null=True, blank=True)
    responsable_destino = models.CharField(max_length=180, blank=True)
    transportista = models.CharField(max_length=180, blank=True)
    placa = models.CharField(max_length=25, blank=True)
    observaciones = models.TextField(blank=True)
    incidencia = models.TextField(blank=True)

    estado = models.CharField(
        max_length=20, choices=Estado.choices, default=Estado.SOLICITADO
    )
    guia_estado = models.CharField(
        max_length=20, choices=GuiaEstado.choices, default=GuiaEstado.SIN_GUIA
    )
    guia_tipo = models.CharField(max_length=30, blank=True)
    guia_serie = models.CharField(max_length=20, blank=True)
    guia_numero = models.CharField(max_length=30, blank=True)
    guia_ruc = models.CharField(max_length=11, blank=True)
    guia_verificada_en = models.DateTimeField(null=True, blank=True)
    guia_verificada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.PROTECT, related_name="guias_traslados_verificadas",
    )

    solicitante = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="traslados_solicitados",
    )
    aprobador = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.PROTECT, related_name="traslados_aprobados",
    )
    despachador = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.PROTECT, related_name="traslados_despachados",
    )
    receptor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.PROTECT, related_name="traslados_recibidos",
    )
    creado_en = models.DateTimeField(auto_now_add=True)
    aprobado_en = models.DateTimeField(null=True, blank=True)
    salida_en = models.DateTimeField(null=True, blank=True)
    recibido_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-creado_en", "-pk")
        permissions = [
            ("aprobar_traslado", "Autorizar traslados"),
            ("verificar_guia_traslado", "Verificar CDR de SUNAT"),
            ("despachar_traslado", "Despachar traslados"),
            ("recibir_traslado", "Confirmar recepcion de traslado"),
            ("ver_todos_traslados", "Ver todos los traslados"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["solicitante", "clave_solicitud"],
                name="logistica_solicitud_unica_usuario",
            ),
            models.CheckConstraint(
                condition=~Q(sede_origen=models.F("sede_destino")) | Q(sede_origen__isnull=True),
                name="logistica_origen_destino_diferentes",
            )
        ]

    def clean(self):
        if self.retorno_de_id:
            if self.sede_origen_id is not None:
                raise ValidationError("El retorno sale de ubicacion externa, no de una sede.")
            if self.destino_tipo != self.Destino.SEDE or not self.sede_destino_id:
                raise ValidationError("El retorno debe entrar a una sede.")
        elif not self.sede_origen_id:
            raise ValidationError("Indica la sede de origen.")
        if self.destino_tipo == self.Destino.SEDE:
            if not self.sede_destino_id:
                raise ValidationError("Indica sede de destino.")
        elif not self.destino_nombre.strip() or not self.destino_direccion.strip():
            raise ValidationError("Indica nombre y direccion del destino externo.")
        if self.destino_tipo == self.Destino.FERIA and not self.evento_nombre.strip():
            raise ValidationError("Indica nombre de la feria.")
        if self.sede_origen_id and self.sede_origen_id == self.sede_destino_id:
            raise ValidationError("Origen y destino deben diferir.")

    def __str__(self):
        return self.codigo or f"Traslado #{self.pk or 'nuevo'}"


class LineaTraslado(models.Model):
    traslado = models.ForeignKey(
        Traslado, on_delete=models.CASCADE, related_name="lineas"
    )
    unidad = models.ForeignKey(
        "inventario.UnidadMaquinaria", null=True, blank=True,
        on_delete=models.PROTECT, related_name="lineas_logistica",
    )
    stock_origen = models.ForeignKey(
        "inventario.StockImplemento", null=True, blank=True,
        on_delete=models.PROTECT, related_name="lineas_logistica",
    )
    cantidad = models.PositiveIntegerField(validators=[MinValueValidator(1)], default=1)
    estado_anterior = models.CharField(max_length=30, blank=True)
    movimiento_salida = models.ForeignKey(
        "inventario.MovimientoImplemento", null=True, blank=True,
        on_delete=models.PROTECT, related_name="+",
    )
    movimiento_entrada = models.ForeignKey(
        "inventario.MovimientoImplemento", null=True, blank=True,
        on_delete=models.PROTECT, related_name="+",
    )
    movimiento_maquinaria = models.ForeignKey(
        "inventario.MovimientoMaquinaria", null=True, blank=True,
        on_delete=models.PROTECT, related_name="+",
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(Q(unidad__isnull=False, stock_origen__isnull=True)
                           | Q(unidad__isnull=True, stock_origen__isnull=False)),
                name="logistica_linea_un_solo_tipo",
            ),
            models.UniqueConstraint(
                fields=["traslado", "unidad"],
                condition=Q(unidad__isnull=False),
                name="logistica_unidad_unica_por_traslado",
            ),
            models.UniqueConstraint(
                fields=["traslado", "stock_origen"],
                condition=Q(stock_origen__isnull=False),
                name="logistica_stock_unico_por_traslado",
            ),
        ]

    def clean(self):
        if bool(self.unidad_id) == bool(self.stock_origen_id):
            raise ValidationError("Selecciona maquinaria O stock de implemento.")
        if self.unidad_id and self.cantidad != 1:
            raise ValidationError("La maquinaria se traslada por numero de serie.")
        if not self.cantidad or self.cantidad < 1:
            raise ValidationError("Cantidad positiva requerida.")


def ruta_documento_traslado(instance, filename):
    sufijo = Path(filename).suffix.lower()[:8]
    return f"traslados/{instance.traslado_id}/{uuid4().hex}{sufijo}"


class DocumentoTraslado(models.Model):
    class Tipo(models.TextChoices):
        GRE_PDF = "gre_pdf", "Guia PDF"
        GRE_XML = "gre_xml", "Guia XML"
        CDR = "cdr", "CDR SUNAT"
        CARGA = "foto_carga", "Foto de carga"
        ENTREGA = "foto_entrega", "Foto de entrega"
        CARGO = "cargo", "Cargo transportista"
        OTRO = "otro", "Otro documento"

    traslado = models.ForeignKey(
        Traslado, on_delete=models.PROTECT, related_name="documentos"
    )
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    archivo = models.FileField(
        storage=PrivateTrasladoStorage(), upload_to=ruta_documento_traslado, max_length=250
    )
    nombre_original = models.CharField(max_length=200)
    subido_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
    )
    subido_en = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ("subido_en", "pk")

    def __str__(self):
        return f"{self.get_tipo_display()} - {self.traslado}"


class EventoTraslado(models.Model):
    traslado = models.ForeignKey(
        Traslado, on_delete=models.PROTECT, related_name="eventos"
    )
    accion = models.CharField(max_length=60)
    estado = models.CharField(max_length=30)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
    )
    descripcion = models.TextField(blank=True)
    fecha = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ("fecha", "pk")
