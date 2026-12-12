from django.contrib import admin
from .emisores_cotizacion import EmisorCotizacionApp


@admin.register(EmisorCotizacionApp)
class EmisorCotizacionAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'referencia', 'razon_social', 'ruc', 'activo')
    search_fields = ('referencia', 'razon_social', 'ruc')
    list_filter = ('activo',)

    def _autorizado(self, request):
        u = request.user
        return (u.is_authenticated and u.is_active and u.is_staff and (
            u.is_superuser or u.groups.filter(name='Administrador_App').exists()
        ))

    def has_module_permission(self, request):
        return self._autorizado(request)

    def has_view_permission(self, request, obj=None):
        return self._autorizado(request)

    def has_add_permission(self, request):
        return request.user.is_active and request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_superuser
