"""CRM propio de Morgillo One. No altera el CMS ni el inventario existente."""
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone
from decimal import Decimal


class ClienteComercial(models.Model):
    vendedor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='clientes_comerciales')
    sede = models.ForeignKey('content.Branch', null=True, blank=True, on_delete=models.PROTECT, related_name='clientes_comerciales')
    nombre = models.CharField(max_length=180)
    documento = models.CharField(max_length=20, blank=True)
    telefono = models.CharField(max_length=40, blank=True)
    correo = models.EmailField(blank=True)
    direccion = models.CharField(max_length=250, blank=True)
    observaciones = models.TextField(blank=True)
    archivado = models.BooleanField(default=False)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-actualizado_en', '-pk']
        constraints = [models.UniqueConstraint(fields=['vendedor', 'documento'], condition=~Q(documento=''), name='ventas_one_cliente_documento_vendedor_unico')]

    def __str__(self):
        return self.nombre


class OportunidadComercial(models.Model):
    ETAPAS = [('prospeccion', 'Prospección'), ('cotizacion', 'Cotización'), ('negociacion', 'Negociación'), ('cierre', 'Cierre')]
    ESTADOS = [('abierta', 'Abierta'), ('cierre_solicitado', 'Cierre solicitado'), ('ganada', 'Ganada confirmada'), ('perdida', 'Perdida')]
    vendedor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='oportunidades_comerciales')
    cliente = models.ForeignKey(ClienteComercial, on_delete=models.PROTECT, related_name='oportunidades')
    titulo = models.CharField(max_length=180)
    marca = models.CharField(max_length=80, blank=True)
    etapa = models.CharField(max_length=16, choices=ETAPAS, default='prospeccion')
    estado = models.CharField(max_length=20, choices=ESTADOS, default='abierta')
    cotizacion = models.OneToOneField('inventario.CotizacionApp', null=True, blank=True, on_delete=models.PROTECT, related_name='oportunidad_comercial')
    monto_confirmado = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    confirmado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name='cierres_confirmados')
    confirmado_en = models.DateTimeField(null=True, blank=True)
    fecha_estimada = models.DateField(null=True, blank=True)
    notas = models.TextField(blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-actualizado_en', '-pk']

    def __str__(self):
        return self.titulo


class ActividadComercial(models.Model):
    TIPOS = [('llamada', 'Llamada'), ('visita', 'Visita'), ('reunion', 'Reunión'), ('mensaje', 'Mensaje'), ('tarea', 'Tarea')]
    vendedor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='actividades_comerciales')
    cliente = models.ForeignKey(ClienteComercial, on_delete=models.PROTECT, related_name='actividades')
    oportunidad = models.ForeignKey(OportunidadComercial, null=True, blank=True, on_delete=models.PROTECT, related_name='actividades')
    tipo = models.CharField(max_length=16, choices=TIPOS)
    descripcion = models.CharField(max_length=500)
    programada_para = models.DateTimeField()
    completada_en = models.DateTimeField(null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['programada_para', '-pk']


class MetaVendedor(models.Model):
    vendedor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='metas_comerciales')
    mes = models.DateField(help_text='Primer día del mes')
    objetivo_usd = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    asignado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='metas_asignadas')
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-mes']
        constraints = [models.UniqueConstraint(fields=['vendedor', 'mes'], name='ventas_one_meta_mes_unica')]


class SolicitudDescuento(models.Model):
    ESTADOS = [('pendiente', 'Pendiente'), ('aprobado', 'Aprobado'), ('rechazado', 'Rechazado')]
    vendedor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='solicitudes_descuento_one')
    cliente = models.ForeignKey(ClienteComercial, on_delete=models.PROTECT, related_name='solicitudes_descuento')
    producto = models.ForeignKey('content.Product', on_delete=models.PROTECT, related_name='solicitudes_descuento_one')
    zona = models.CharField(max_length=1, choices=[('S','Selva'),('C','Costa')])
    version_precio = models.PositiveIntegerField()
    porcentaje = models.DecimalField(max_digits=5, decimal_places=2, validators=[MinValueValidator(Decimal('0.01')), MaxValueValidator(Decimal('100.00'))])
    motivo = models.CharField(max_length=500)
    cantidad_autorizada = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(1000)])
    cotizacion_aplicada = models.ForeignKey('inventario.CotizacionApp', null=True, blank=True, on_delete=models.PROTECT, related_name='descuentos_autorizados', editable=False)
    estado = models.CharField(max_length=12, choices=ESTADOS, default='pendiente')
    resuelto_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name='descuentos_resueltos_one')
    resuelto_en = models.DateTimeField(null=True, blank=True)
    comentario_resolucion = models.CharField(max_length=500, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-pk']


class AvisoComercial(models.Model):
    CATEGORIAS = [('general','General'),('precios','Precios'),('productos','Productos'),('campana','Campaña')]
    titulo = models.CharField(max_length=180)
    contenido = models.TextField()
    categoria = models.CharField(max_length=20, choices=CATEGORIAS, default='general')
    sede = models.ForeignKey('content.Branch', null=True, blank=True, on_delete=models.PROTECT, related_name='avisos_comerciales')
    publicado = models.BooleanField(default=False)
    visible_desde = models.DateTimeField(default=timezone.now)
    visible_hasta = models.DateTimeField(null=True, blank=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='avisos_creados_one')
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-visible_desde', '-pk']


class RegistroAuditoriaComercial(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    entidad = models.CharField(max_length=64)
    objeto_id = models.PositiveBigIntegerField()
    accion = models.CharField(max_length=40)
    detalle = models.JSONField(default=dict)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-pk']


# MORGILLO_ONE_FLUJOS_MODELOS_V1: historial de lectura y preferencias por asesor.
class LecturaAvisoVendedor(models.Model):
    vendedor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='avisos_leidos_one')
    aviso = models.ForeignKey('ventas_one.AvisoComercial', on_delete=models.CASCADE, related_name='lecturas_one')
    leido_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['vendedor', 'aviso'], name='ventas_one_lectura_unica')]
        ordering = ['-leido_en']


class PreferenciasVendedor(models.Model):
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='preferencias_one')
    avisos_internos = models.BooleanField(default=True)
    campanas = models.BooleanField(default=True)
    recordatorios = models.BooleanField(default=True)
    actualizado_en = models.DateTimeField(auto_now=True)
