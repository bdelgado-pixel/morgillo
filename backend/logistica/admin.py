from django.contrib import admin
from .models import Traslado, LineaTraslado, DocumentoTraslado, EventoTraslado
from .services import puede_administrar


class SoloLecturaAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return puede_administrar(request.user)

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return tuple(f.name for f in self.model._meta.fields if f.name != "id")


class LineaInline(admin.TabularInline):
    model = LineaTraslado
    extra = 0
    can_delete = False
    max_num = 0
    fields = ("unidad", "stock_origen", "cantidad", "movimiento_salida", "movimiento_entrada", "movimiento_maquinaria")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


class DocInline(admin.TabularInline):
    model = DocumentoTraslado
    extra = 0
    can_delete = False
    max_num = 0
    fields = ("tipo", "nombre_original", "subido_en", "subido_por")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


class EventoInline(admin.TabularInline):
    model = EventoTraslado
    extra = 0
    can_delete = False
    max_num = 0
    fields = ("fecha", "accion", "estado", "usuario", "descripcion")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Traslado)
class TrasladoAdmin(SoloLecturaAdmin):
    list_display = ("codigo", "estado", "destino_tipo", "sede_origen", "sede_destino",
                    "destino_nombre", "guia_estado", "solicitante", "creado_en")
    list_filter = ("estado", "destino_tipo", "guia_estado", "sede_origen")
    search_fields = ("codigo", "destino_nombre", "evento_nombre", "guia_numero", "guia_serie")
    inlines = (LineaInline, DocInline, EventoInline)
    list_per_page = 30

    def has_module_permission(self, request):
        return puede_administrar(request.user)


@admin.register(DocumentoTraslado)
class DocumentoTrasladoAdmin(SoloLecturaAdmin):
    list_display = ("traslado", "tipo", "nombre_original", "subido_por", "subido_en")
    search_fields = ("traslado__codigo", "nombre_original")
    exclude = ("archivo",)  # Nunca ofrecer una URL de acceso directo al archivo privado.

    def has_module_permission(self, request):
        return puede_administrar(request.user)


@admin.register(EventoTraslado)
class EventoTrasladoAdmin(SoloLecturaAdmin):
    list_display = ("traslado", "accion", "estado", "usuario", "fecha")
    search_fields = ("traslado__codigo", "accion")

    def has_module_permission(self, request):
        return puede_administrar(request.user)
