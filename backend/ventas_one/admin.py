from django.contrib import admin
from .models import ClienteComercial, OportunidadComercial, ActividadComercial, MetaVendedor, SolicitudDescuento, AvisoComercial, RegistroAuditoriaComercial
from .security import gerente


class SoloAdminApp(admin.ModelAdmin):
    def has_module_permission(self, request):
        return gerente(request.user)
    def has_view_permission(self, request, obj=None):
        return gerente(request.user)
    def has_add_permission(self, request):
        return False  # crear por API con auditoria
    def has_change_permission(self, request, obj=None):
        return False  # resoluciones y cierres solamente por API auditada
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ClienteComercial)
class ClienteAdmin(SoloAdminApp):
    list_display = ('id', 'nombre', 'documento', 'vendedor', 'sede', 'archivado')
    search_fields = ('nombre', 'documento', 'vendedor__username')
    list_filter = ('archivado', 'sede')
    readonly_fields = ('creado_en', 'actualizado_en')


@admin.register(OportunidadComercial)
class OportunidadAdmin(SoloAdminApp):
    list_display = ('id','titulo','cliente','vendedor','etapa','estado','monto_confirmado')
    search_fields = ('titulo', 'cliente__nombre', 'vendedor__username')
    list_filter = ('estado', 'etapa')
    # Ganadas y aprobaciones solamente deben confirmarse mediante la API auditada.
    readonly_fields = ('estado','monto_confirmado','confirmado_por','confirmado_en','creado_en','actualizado_en')


@admin.register(ActividadComercial)
class AgendaAdmin(SoloAdminApp):
    list_display = ('id','tipo','cliente','vendedor','programada_para','completada_en')
    list_filter = ('tipo',)
    readonly_fields = ('completada_en','creado_en')


@admin.register(MetaVendedor)
class MetaAdmin(SoloAdminApp):
    list_display = ('vendedor','mes','objetivo_usd','asignado_por')
    list_filter = ('mes',)
    readonly_fields = ('actualizado_en',)


@admin.register(SolicitudDescuento)
class DescuentoAdmin(SoloAdminApp):
    list_display = ('id','vendedor','producto','zona','porcentaje','estado','resuelto_por')
    list_filter = ('estado','zona')
    readonly_fields = ('estado','resuelto_por','resuelto_en','comentario_resolucion','creado_en')


@admin.register(AvisoComercial)
class AvisoAdmin(SoloAdminApp):
    list_display = ('titulo','categoria','sede','publicado','visible_desde')
    list_filter = ('categoria','publicado','sede')
    search_fields = ('titulo',)
    readonly_fields = ('creado_en',)
    def has_add_permission(self, request):
        return gerente(request.user)
    def has_change_permission(self, request, obj=None):
        return gerente(request.user)


@admin.register(RegistroAuditoriaComercial)
class AuditoriaAdmin(SoloAdminApp):
    list_display = ('fecha','actor','accion','entidad','objeto_id')
    list_filter = ('entidad','accion')
    readonly_fields = ('fecha','actor','accion','entidad','objeto_id','detalle')
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
