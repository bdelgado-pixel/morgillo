from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.html import format_html
from django.contrib import admin
from .models import UnidadMaquinaria, MovimientoMaquinaria


@admin.register(UnidadMaquinaria)
class UnidadMaquinariaAdmin(admin.ModelAdmin):

    list_display = (
        "producto",
        "sede",
        "numero_serie",
        "estado",
        "origen",
        "aprobada_publicacion",
    )

    list_filter = (
        "estado",
        "origen",
        "sede",
        "aprobada_publicacion",
    )

    search_fields = (
        "producto__name",
        "producto__model",
        "numero_serie",
    )

    raw_id_fields = ("producto", "sede")
    list_select_related = ("producto", "sede")
    list_per_page = 25
    change_list_template = "admin/inventario/unidadmaquinaria/change_list_masiva_v2.html"

    def get_list_display(self, request):
        return tuple(super().get_list_display(request)) + ("accion_movimiento",)

    @admin.display(description="Movimientos")
    def accion_movimiento(self, obj):
        url = reverse(
            "admin:inventario_unidadmaquinaria_mover",
            args=[obj.pk]
        )
        return format_html('<a class="button" href="{}">Mover / Feria</a>', url)

    def carga_masiva_view(self, request):
        from .carga_masiva import vista_carga_masiva
        return vista_carga_masiva(self, request)

    def get_urls(self):
        return [
            path(
                "carga-masiva/",
                self.admin_site.admin_view(self.carga_masiva_view),
                name="inventario_unidadmaquinaria_carga_masiva",
            ),

            path(
                "<int:unidad_id>/mover/",
                self.admin_site.admin_view(self.mover_view),
                name="inventario_unidadmaquinaria_mover"
            )
        ] + super().get_urls()

    def mover_view(self, request, unidad_id):
        # MORGILLO_GUARD_LOGISTICA: traslado antiguo bloqueado.
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied('Usa el modulo de Logistica para registrar el traslado y su guia.')
        unidad = get_object_or_404(
            UnidadMaquinaria.objects.select_related("producto", "sede"),
            pk=unidad_id
        )
        if not self.has_change_permission(request, unidad):
            raise PermissionDenied

        class MovimientoForm(forms.Form):
            tipo = forms.ChoiceField(
                label="Que deseas hacer",
                choices=MovimientoMaquinaria.Tipo.choices
            )
            sede_destino = forms.ModelChoiceField(
                label="Sede de destino",
                queryset=unidad.sede.__class__.objects.exclude(
                    pk=unidad.sede_id
                ).order_by("name"),
                required=False
            )
            feria = forms.CharField(
                label="Nombre de la feria", max_length=160,
                required=False
            )
            ubicacion = forms.CharField(
                label="Ciudad / lugar de la feria", max_length=160,
                required=False
            )
            retorno_previsto = forms.DateField(
                label="Retorno previsto", required=False,
                widget=forms.DateInput(attrs={"type": "date"}),
                input_formats=["%Y-%m-%d"]
            )
            responsable = forms.CharField(
                label="Responsable", max_length=150,
                required=False
            )
            observaciones = forms.CharField(
                label="Observaciones", required=False,
                widget=forms.Textarea(attrs={"rows": 3})
            )

            def clean(self):
                data = super().clean()
                tipo = data.get("tipo")

                if tipo == "traslado" and not data.get("sede_destino"):
                    self.add_error("sede_destino", "Selecciona la nueva sede.")

                if tipo == "feria":
                    if not data.get("feria"):
                        self.add_error("feria", "Indica el nombre de la feria.")
                    if not data.get("ubicacion"):
                        self.add_error("ubicacion", "Indica donde sera la feria.")

                return data

        form = MovimientoForm(
            request.POST if request.method == "POST" else None
        )

        if request.method == "POST" and form.is_valid():
            data = form.cleaned_data
            tipo = data["tipo"]

            try:
                with transaction.atomic():
                    u = get_object_or_404(
                        UnidadMaquinaria.objects.select_for_update(),
                        pk=unidad_id
                    )

                    if u.estado == UnidadMaquinaria.Estado.VENDIDA:
                        raise ValidationError(
                            "No puedes mover una maquinaria vendida."
                        )

                    if u.estado == UnidadMaquinaria.Estado.EN_FERIA:
                        if tipo != "retorno":
                            raise ValidationError(
                                "Primero registra el retorno de la feria."
                            )
                    elif tipo == "retorno":
                        raise ValidationError(
                            "Esta maquinaria no esta actualmente en feria."
                        )

                    origen = u.sede

                    antes_auditoria = {
                        "sede_id": u.sede_id,
                        "sede": u.sede.name,
                        "estado": u.estado,
                        "feria": u.feria_actual,
                        "ubicacion": u.ubicacion_temporal,
                    }
                    destino = None
                    feria = ""
                    ubicacion = ""
                    previsto = None

                    if tipo == "traslado":
                        destino = data["sede_destino"]
                        if destino.pk == origen.pk:
                            raise ValidationError(
                                "Elige una sede diferente."
                            )
                        u.sede = destino
                        u.save(update_fields=["sede"])

                    elif tipo == "feria":
                        if u.estado != UnidadMaquinaria.Estado.DISPONIBLE:
                            raise ValidationError(
                                "Solo una maquinaria disponible puede enviarse a feria."
                            )
                        feria = data["feria"].strip()
                        ubicacion = data["ubicacion"].strip()
                        previsto = data["retorno_previsto"]

                        u.estado_antes_feria = u.estado
                        u.estado = UnidadMaquinaria.Estado.EN_FERIA
                        u.feria_actual = feria
                        u.ubicacion_temporal = ubicacion
                        u.fecha_retorno_prevista = previsto
                        u.save(update_fields=[
                            "estado", "estado_antes_feria", "feria_actual",
                            "ubicacion_temporal", "fecha_retorno_prevista"
                        ])

                    elif tipo == "retorno":
                        feria = u.feria_actual
                        ubicacion = u.ubicacion_temporal
                        previsto = u.fecha_retorno_prevista
                        destino = origen

                        estados = {
                            codigo for codigo, _ in
                            UnidadMaquinaria.Estado.choices
                        }
                        anterior = u.estado_antes_feria
                        if anterior not in estados or anterior == "en_feria":
                            anterior = UnidadMaquinaria.Estado.DISPONIBLE

                        u.estado = anterior
                        u.estado_antes_feria = ""
                        u.feria_actual = ""
                        u.ubicacion_temporal = ""
                        u.fecha_retorno_prevista = None
                        u.save(update_fields=[
                            "estado", "estado_antes_feria", "feria_actual",
                            "ubicacion_temporal", "fecha_retorno_prevista"
                        ])

                    MovimientoMaquinaria.objects.create(
                        unidad=u,
                        tipo=tipo,
                        sede_origen=origen,
                        sede_destino=destino,
                        feria=feria,
                        ubicacion=ubicacion,
                        retorno_previsto=previsto,
                        responsable=data["responsable"],
                        observaciones=data["observaciones"],
                        usuario=request.user
                    )

                    from .servicio_auditoria import registrar_evento

                    registrar_evento(
                        usuario=request.user,
                        accion="TRASLADO" if tipo == "traslado" else "STOCK",
                        entidad="UnidadMaquinaria",
                        objeto_id=u.pk,
                        anterior=antes_auditoria,
                        nuevo={
                            "sede_id": u.sede_id,
                            "sede": u.sede.name,
                            "estado": u.estado,
                            "feria": u.feria_actual,
                            "ubicacion": u.ubicacion_temporal,
                            "tipo_movimiento": tipo,
                        },
                        motivo=(
                            data.get("observaciones") or
                            f"Movimiento de maquinaria: {tipo}"
                        ),
                        sede=u.sede.name,
                    )

                messages.success(request, "Movimiento registrado correctamente.")
                return redirect(
                    reverse("admin:inventario_unidadmaquinaria_changelist")
                )

            except ValidationError as error:
                form.add_error(None, error)

        contexto = {
            **self.admin_site.each_context(request),
            "title": "Movimiento de maquinaria",
            "opts": self.model._meta,
            "unidad": unidad,
            "form": form
        }
        return TemplateResponse(
            request,
            "admin/inventario/unidadmaquinaria/mover.html",
            contexto
        )

# Administracion de implementos y movimientos
from . import implementos_admin


@admin.register(MovimientoMaquinaria)
class MovimientoMaquinariaAdmin(admin.ModelAdmin):
    list_display = (
        "fecha", "unidad", "tipo", "sede_origen", "sede_destino",
        "feria", "ubicacion", "responsable", "usuario"
    )
    list_filter = ("tipo", "sede_origen", "sede_destino")
    search_fields = (
        "unidad__numero_serie", "unidad__producto__name",
        "feria", "responsable"
    )
    list_select_related = (
        "unidad", "unidad__producto", "sede_origen",
        "sede_destino", "usuario"
    )
    readonly_fields = (
        "unidad", "tipo", "sede_origen", "sede_destino",
        "feria", "ubicacion", "retorno_previsto",
        "responsable", "observaciones", "usuario", "fecha"
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return request.user.has_perm("inventario.view_movimientomaquinaria")

    def has_delete_permission(self, request, obj=None):
        return False

from .admin_reservas import ReservaMaquinariaAdmin

from . import admin_usuarios

from . import admin_vendedores

from . import admin_emisores_cotizacion
