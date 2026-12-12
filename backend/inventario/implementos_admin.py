"""Interfaz de stock de implementos dentro del CMS original."""
from django import forms
from django.contrib import admin
from django.db import transaction
from django.db.models import F, Sum
from django.urls import reverse
from django.utils.html import format_html

from content.models import Product
from .implementos_models import StockImplemento, MovimientoImplemento


class StockImplementoForm(forms.ModelForm):
    cantidad_inicial = forms.IntegerField(
        label='Cantidad inicial', required=False, min_value=0, initial=0,
        help_text='Solo al crear. Se registrara automaticamente una entrada en el historial.',
    )

    class Meta:
        model = StockImplemento
        fields = ('producto', 'sede', 'stock_minimo')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields.pop('cantidad_inicial', None)

    def clean_producto(self):
        producto = self.cleaned_data['producto']
        if producto.category.slug != 'implementos':
            raise forms.ValidationError('Selecciona un producto de la categoria Implementos.')
        return producto


class MovimientoImplementoForm(forms.ModelForm):
    class Meta:
        model = MovimientoImplemento
        fields = ('stock', 'tipo', 'cantidad', 'detalle')
        widgets = {'detalle': forms.TextInput(attrs={'placeholder': 'Ej. recepcion, venta, traslado...'})}

    def clean(self):
        datos = super().clean()
        stock = datos.get('stock')
        cantidad = datos.get('cantidad')
        if stock and cantidad and datos.get('tipo') == MovimientoImplemento.SALIDA:
            stock.refresh_from_db(fields=['cantidad'])
            if cantidad > stock.cantidad:
                self.add_error('cantidad', f'Hay {stock.cantidad} unidades disponibles en esa sede.')
        return datos


class EstadoStockFiltro(admin.SimpleListFilter):
    title = 'nivel de stock'
    parameter_name = 'nivel'

    def lookups(self, request, model_admin):
        return [('bajo', 'Stock bajo o agotado'), ('agotado', 'Agotado'), ('normal', 'Disponible sin alerta')]

    def queryset(self, request, queryset):
        if self.value() == 'bajo':
            return queryset.filter(cantidad__lte=F('stock_minimo'))
        if self.value() == 'agotado':
            return queryset.filter(cantidad=0)
        if self.value() == 'normal':
            return queryset.filter(cantidad__gt=F('stock_minimo'))
        return queryset


@admin.register(StockImplemento)
class StockImplementoAdmin(admin.ModelAdmin):

    def get_list_display(self, request):
        return tuple(super().get_list_display(request)) + ("trasladar_sede",)

    @admin.display(description="Traslado")
    def trasladar_sede(self, obj):
        from django.urls import reverse
        from django.utils.html import format_html

        url = reverse(
            "admin:inventario_stockimplemento_trasladar",
            args=[obj.pk],
        )
        return format_html(
            '<a class="button" href="{}">Trasladar</a>', url
        )

    def get_urls(self):
        from django.urls import path

        urls = [
            path(
                "<int:stock_id>/trasladar/",
                self.admin_site.admin_view(self.traslado_view),
                name="inventario_stockimplemento_trasladar",
            )
        ]
        return urls + super().get_urls()

    def traslado_view(self, request, stock_id):
        # MORGILLO_GUARD_LOGISTICA: traslado antiguo bloqueado.
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied('Usa el modulo de Logistica para registrar el traslado y su guia.')
        from uuid import uuid4
        from django import forms
        from django.contrib import messages
        from django.core.exceptions import PermissionDenied, ValidationError
        from django.db import transaction
        from django.shortcuts import get_object_or_404, redirect
        from django.template.response import TemplateResponse
        from django.urls import reverse
        from content.models import Branch
        from .implementos_models import StockImplemento, MovimientoImplemento

        origen = get_object_or_404(
            StockImplemento.objects.select_related("producto", "sede"),
            pk=stock_id,
        )
        if not self.has_change_permission(request, origen):
            raise PermissionDenied

        class TrasladoForm(forms.Form):
            destino = forms.ModelChoiceField(
                label="Sede de destino",
                queryset=Branch.objects.exclude(
                    pk=origen.sede_id
                ).order_by("name"),
            )
            cantidad = forms.IntegerField(
                label="Cantidad a trasladar", min_value=1
            )
            motivo = forms.CharField(
                label="Referencia / observaciones",
                max_length=120,
                required=False,
            )

        form = TrasladoForm(
            request.POST if request.method == "POST" else None
        )

        if request.method == "POST" and form.is_valid():
            destino = form.cleaned_data["destino"]
            cantidad = form.cleaned_data["cantidad"]
            motivo = form.cleaned_data["motivo"]

            try:
                with transaction.atomic():
                    stock_destino, _ = StockImplemento.objects.get_or_create(
                        producto_id=origen.producto_id,
                        sede=destino,
                        defaults={"cantidad": 0, "stock_minimo": 2},
                    )

                    # Bloqueo en orden estable para bases como PostgreSQL.
                    list(
                        StockImplemento.objects.select_for_update()
                        .filter(pk__in=[origen.pk, stock_destino.pk])
                        .order_by("pk")
                    )

                    actual = StockImplemento.objects.get(pk=origen.pk)

                    if actual.cantidad < cantidad:
                        raise ValidationError(
                            "No hay unidades suficientes en la sede de origen."
                        )

                    referencia = "TR-" + uuid4().hex[:8].upper()

                    MovimientoImplemento.objects.create(
                        stock=actual,
                        tipo=MovimientoImplemento.SALIDA,
                        cantidad=cantidad,
                        usuario=request.user,
                        detalle=(
                            f"{referencia} | Destino: {destino.name} | {motivo}"
                        )[:250],
                    )

                    MovimientoImplemento.objects.create(
                        stock=stock_destino,
                        tipo=MovimientoImplemento.ENTRADA,
                        cantidad=cantidad,
                        usuario=request.user,
                        detalle=(
                            f"{referencia} | Origen: {origen.sede.name} | {motivo}"
                        )[:250],
                    )

                messages.success(
                    request,
                    f"Traslado completado: {cantidad} unidades "
                    f"de {origen.sede} a {destino}.",
                )
                return redirect(
                    reverse("admin:inventario_stockimplemento_changelist")
                )

            except ValidationError as error:
                form.add_error(None, error)

        contexto = {
            **self.admin_site.each_context(request),
            "title": "Trasladar implemento",
            "opts": self.model._meta,
            "origen": origen,
            "form": form,
        }

        return TemplateResponse(
            request,
            "admin/inventario/stockimplemento/trasladar.html",
            contexto,
        )

    form = StockImplementoForm
    change_list_template = 'admin/inventario/stockimplemento/change_list.html'
    list_display = ('miniatura', 'implemento', 'sede', 'cantidad_visible', 'minimo_visible', 'situacion', 'registrar_movimiento')
    list_display_links = ('implemento',)
    list_filter = (EstadoStockFiltro, 'sede', 'producto__brand')
    search_fields = ('producto__name', 'producto__model', 'producto__brand__name', 'sede__name')
    autocomplete_fields = ('producto', 'sede')
    list_select_related = ('producto', 'sede', 'producto__brand')
    readonly_fields = ('cantidad', 'actualizado')
    list_per_page = 30

    def get_fields(self, request, obj=None):
        if obj:
            return ('producto', 'sede', 'cantidad', 'stock_minimo', 'actualizado')
        return ('producto', 'sede', 'cantidad_inicial', 'stock_minimo')

    def get_readonly_fields(self, request, obj=None):
        return ('producto', 'sede', 'cantidad', 'actualizado') if obj else ()

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'producto':
            kwargs['queryset'] = Product.objects.filter(category__slug='implementos').select_related('brand').order_by('name')
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    @transaction.atomic
    def save_model(self, request, obj, form, change):
        obj.full_clean(exclude=['cantidad'])
        super().save_model(request, obj, form, change)
        if not change:
            inicial = form.cleaned_data.get('cantidad_inicial') or 0
            if inicial:
                MovimientoImplemento.objects.create(
                    stock=obj, tipo=MovimientoImplemento.ENTRADA,
                    cantidad=inicial, detalle='Inventario inicial', usuario=request.user,
                )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('producto', 'producto__brand', 'sede').prefetch_related('producto__gallery__asset')

    @admin.display(description='Foto')
    def miniatura(self, obj):
        imagen = next(iter(obj.producto.gallery.all()), None)
        if not imagen:
            return 'Sin imagen'
        return format_html('<img src="/api/media/{}/" alt="" style="width:72px;height:52px;object-fit:contain;border-radius:8px;background:#f2f3f7">', imagen.asset_id)

    @admin.display(description='Implemento', ordering='producto__name')
    def implemento(self, obj):
        return format_html('<strong>{}</strong><br><small>{}</small>', obj.producto.name, obj.producto.model)

    @admin.display(description='Existencias', ordering='cantidad')
    def cantidad_visible(self, obj):
        return format_html('<strong style="font-size:20px">{}</strong>', obj.cantidad)

    @admin.display(description='Stock minimo', ordering='stock_minimo')
    def minimo_visible(self, obj):
        return obj.stock_minimo

    @admin.display(description='Estado')
    def situacion(self, obj):
        if obj.cantidad == 0:
            return format_html('<strong style="color:#c21b25">Agotado</strong>')
        if obj.stock_bajo:
            return format_html('<strong style="color:#ae6f00">Stock bajo</strong>')
        return format_html('<strong style="color:#17804d">Disponible</strong>')

    @admin.display(description='Acciones')
    def registrar_movimiento(self, obj):
        url = reverse('admin:inventario_movimientoimplemento_add')
        return format_html('<a href="{}?stock={}">Registrar entrada o salida</a>', url, obj.pk)

    def changelist_view(self, request, extra_context=None):
        qs = self.get_queryset(request)
        total = qs.aggregate(v=Sum('cantidad'))['v'] or 0
        bajo = sum(1 for s in qs if s.stock_bajo)
        ctx = dict(extra_context or {})
        ctx.update({'mg_total_unidades': total, 'mg_bajo': bajo, 'mg_referencias': qs.count(),
                    'mg_sedes': qs.values('sede_id').distinct().count()})
        return super().changelist_view(request, extra_context=ctx)


@admin.register(MovimientoImplemento)
class MovimientoImplementoAdmin(admin.ModelAdmin):
    form = MovimientoImplementoForm
    list_display = ('fecha', 'stock', 'tipo', 'cantidad', 'detalle', 'usuario')
    list_filter = ('tipo', 'stock__sede')
    search_fields = ('stock__producto__name', 'stock__producto__model', 'stock__sede__name', 'detalle')
    autocomplete_fields = ('stock',)
    list_select_related = ('stock', 'stock__producto', 'stock__sede', 'usuario')
    date_hierarchy = 'fecha'
    list_per_page = 35

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        obj.usuario = request.user
        super().save_model(request, obj, form, change)
