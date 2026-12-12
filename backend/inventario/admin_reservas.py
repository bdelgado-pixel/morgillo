from django import forms
from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import UnidadMaquinaria
from .reservas import ReservaMaquinaria, EventoReserva
from .servicios_reservas import cerrar_reserva


class FormularioReserva(forms.ModelForm):
    class Meta:
        model = ReservaMaquinaria
        fields = [
            "unidad", "cliente", "asesor",
            "plazo_dias", "observaciones",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.fields["unidad"].queryset = (
                UnidadMaquinaria.objects.filter(
                    estado="disponible"
                ).select_related("producto", "sede")
            )

    def clean(self):
        datos = super().clean()

        if not self.instance.pk:
            unidad = datos.get("unidad")
            if unidad and unidad.estado != "disponible":
                self.add_error(
                    "unidad", "Esta maquinaria no esta disponible."
                )

        elif "plazo_dias" in self.changed_data:
            nuevo = datos.get("plazo_dias")
            actual = self.instance

            if actual.estado != "activa":
                self.add_error("plazo_dias", "La reserva ya fue cerrada.")
            elif actual.fecha_vencimiento <= timezone.now():
                self.add_error("plazo_dias", "La reserva ya vencio.")
            elif nuevo is not None and nuevo <= actual.plazo_dias:
                self.add_error(
                    "plazo_dias",
                    "Indica un total de dias mayor al anterior."
                )

        return datos


class HistorialInline(admin.TabularInline):
    model = EventoReserva
    extra = 0
    fields = ("fecha", "tipo", "usuario", "detalle")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ReservaMaquinaria)
class ReservaMaquinariaAdmin(admin.ModelAdmin):
    form = FormularioReserva
    list_display = (
        "unidad", "cliente", "asesor",
        "plazo_dias", "fecha_vencimiento", "estado",
    )
    list_filter = ("estado",)
    search_fields = (
        "cliente", "asesor",
        "unidad__numero_serie", "unidad__producto__name",
    )
    readonly_fields = (
        "fecha_inicio", "fecha_vencimiento",
        "fecha_cierre", "estado", "creado_por",
    )
    fields = (
        "unidad", "cliente", "asesor", "plazo_dias",
        "observaciones", "fecha_inicio", "fecha_vencimiento",
        "fecha_cierre", "estado", "creado_por",
    )
    inlines = [HistorialInline]
    actions = ["confirmar_venta", "cancelar_reserva"]

    def get_readonly_fields(self, request, obj=None):
        base = tuple(super().get_readonly_fields(request, obj))
        if obj:
            base += ("unidad", "cliente", "asesor", "observaciones")
            if obj.estado != "activa":
                base += ("plazo_dias",)
        return base

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        if not change:
            obj.creado_por = request.user
        super().save_model(request, obj, form, change)

    @admin.action(description="Confirmar venta de reservas seleccionadas")
    def confirmar_venta(self, request, queryset):
        self._cerrar(request, queryset, "vendida")

    @admin.action(description="Cancelar y liberar reservas seleccionadas")
    def cancelar_reserva(self, request, queryset):
        self._cerrar(request, queryset, "cancelada")

    def _cerrar(self, request, queryset, destino):
        correctas = 0
        for reserva in queryset:
            try:
                if cerrar_reserva(
                    reserva.pk, destino, usuario=request.user
                ):
                    correctas += 1
            except ValidationError as error:
                self.message_user(
                    request, str(error), level=messages.ERROR
                )

        if correctas:
            self.message_user(
                request,
                f"{correctas} reservas actualizadas correctamente.",
                level=messages.SUCCESS,
            )