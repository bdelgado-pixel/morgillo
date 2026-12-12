"""Control de implementos ligado al catalogo y las sedes existentes de Morgillo.

No modifica ni duplica fichas de Product. Movimientos inmutables en el admin;
la cantidad solo se modifica al registrar una entrada o salida.
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.db.models import F
from django.utils import timezone


class StockImplemento(models.Model):
    producto = models.ForeignKey(
        'content.Product', verbose_name='Implemento del catalogo',
        on_delete=models.PROTECT, related_name='existencias_implemento',
        limit_choices_to={'category__slug': 'implementos'},
    )
    sede = models.ForeignKey(
        'content.Branch', verbose_name='Sede / almacen',
        on_delete=models.PROTECT, related_name='existencias_implemento',
    )
    cantidad = models.PositiveIntegerField('Existencias', default=0, editable=False)
    stock_minimo = models.PositiveIntegerField('Alerta cuando queden', default=2)
    actualizado = models.DateTimeField('Ultima actualizacion', auto_now=True)

    class Meta:
        verbose_name = 'stock de implemento'
        verbose_name_plural = 'Stock de implementos'
        ordering = ('producto__name', 'sede__name')
        constraints = [
            models.UniqueConstraint(
                fields=['producto', 'sede'],
                name='unique_stock_implemento_sede',
            ),
        ]

    def __str__(self):
        return f'{self.producto} / {self.sede}'

    @property
    def stock_bajo(self):
        return self.cantidad <= self.stock_minimo

    def clean(self):
        super().clean()
        if self.producto_id:
            from content.models import Product
            if not Product.objects.filter(pk=self.producto_id, category__slug='implementos').exists():
                raise ValidationError({'producto': 'Selecciona un producto de la categoria Implementos.'})


class MovimientoImplemento(models.Model):
    ENTRADA = 'entrada'
    SALIDA = 'salida'
    TIPOS = [(ENTRADA, 'Entrada'), (SALIDA, 'Salida')]

    stock = models.ForeignKey(
        StockImplemento, verbose_name='Implemento y sede',
        on_delete=models.PROTECT, related_name='movimientos',
    )
    tipo = models.CharField('Movimiento', max_length=7, choices=TIPOS)
    cantidad = models.PositiveIntegerField('Cantidad', validators=[MinValueValidator(1)])
    detalle = models.CharField('Motivo / referencia', max_length=250, blank=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name='Registrado por',
        on_delete=models.SET_NULL, null=True, blank=True, editable=False,
    )
    fecha = models.DateTimeField('Fecha y hora', default=timezone.now, editable=False)

    class Meta:
        verbose_name = 'movimiento de implemento'
        verbose_name_plural = 'Movimientos de implementos'
        ordering = ('-fecha', '-pk')

    def __str__(self):
        return f'{self.get_tipo_display()} {self.cantidad} — {self.stock}'

    def clean(self):
        super().clean()
        if self.pk:
            raise ValidationError('No se puede modificar un movimiento registrado.')
        if self.cantidad is not None and self.cantidad < 1:
            raise ValidationError({'cantidad': 'La cantidad debe ser mayor que cero.'})
        if self.stock_id and self.tipo == self.SALIDA and self.cantidad:
            if not StockImplemento.objects.filter(pk=self.stock_id, cantidad__gte=self.cantidad).exists():
                raise ValidationError({'cantidad': 'No hay existencias suficientes en esta sede.'})

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError('Los movimientos ya registrados no se pueden editar.')
        if self.cantidad is None or self.cantidad <= 0 or self.tipo not in (self.ENTRADA, self.SALIDA):
            raise ValidationError('Indica una entrada/salida y una cantidad positiva.')
        if not self.stock_id:
            raise ValidationError('Selecciona el implemento y sede.')

        # Update condicional protege contra salidas simultaneas incluso en SQLite.
        with transaction.atomic():
            if self.tipo == self.SALIDA:
                changed = StockImplemento.objects.filter(
                    pk=self.stock_id, cantidad__gte=self.cantidad,
                ).update(cantidad=F('cantidad') - self.cantidad, actualizado=timezone.now())
                if not changed:
                    raise ValidationError('No hay existencias suficientes para realizar esta salida.')
            else:
                changed = StockImplemento.objects.filter(pk=self.stock_id).update(
                    cantidad=F('cantidad') + self.cantidad, actualizado=timezone.now(),
                )
                if not changed:
                    raise ValidationError('No existe el stock seleccionado.')
            super().save(*args, **kwargs)

            from .servicio_auditoria import registrar_evento

            stock_actual = StockImplemento.objects.select_related(
                "producto", "sede"
            ).get(pk=self.stock_id)

            cantidad_nueva = stock_actual.cantidad
            cantidad_anterior = (
                cantidad_nueva - self.cantidad
                if self.tipo == self.ENTRADA
                else cantidad_nueva + self.cantidad
            )

            registrar_evento(
                usuario=self.usuario,
                accion="STOCK",
                entidad="StockImplemento",
                objeto_id=self.stock_id,
                anterior={
                    "cantidad": cantidad_anterior,
                    "producto_id": stock_actual.producto_id,
                    "sede_id": stock_actual.sede_id,
                },
                nuevo={
                    "cantidad": cantidad_nueva,
                    "producto_id": stock_actual.producto_id,
                    "sede_id": stock_actual.sede_id,
                    "movimiento_id": self.pk,
                    "tipo": self.tipo,
                },
                motivo=self.detalle.strip() if self.detalle.strip()
                    else f"Movimiento de implemento: {self.tipo}",
                sede=stock_actual.sede.name,
            )
