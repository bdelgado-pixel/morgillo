from .api_stock_vendedor import stock_vendedor_app
from .api_tipo_cambio import tipo_cambio_app
from .api_precios_zona import listar_precios_zona, actualizar_precio_zona
from .api_cotizaciones import cotizaciones_app, detalle_cotizacion_app
from .api_precios import precios_app, actualizar_precio_app
from django.urls import path
from .api_app import LoginApp, catalogo_app, stock_app, auditoria_app

urlpatterns = [
    path("tipo-cambio/", tipo_cambio_app, name="app_tipo_cambio"),
    path("precios-zona/", listar_precios_zona, name="app_precios_zona"),
    path("precios-zona/<int:producto_id>/<str:zona>/", actualizar_precio_zona, name="app_actualizar_precio_zona"),
    path("cotizaciones/", cotizaciones_app, name="app_cotizaciones"),
    path("cotizaciones/<int:cotizacion_id>/", detalle_cotizacion_app, name="app_detalle_cotizacion"),
    path("precios/", precios_app, name="app_precios"),
    path("precios/<int:producto_id>/", actualizar_precio_app, name="app_actualizar_precio"),
    path("login/", LoginApp.as_view(), name="app_login"),
    path("catalogo/", catalogo_app, name="app_catalogo"),
    path("stock/", stock_vendedor_app, name="app_stock"),
    path("auditoria/", auditoria_app, name="app_auditoria"),
]
from .api_emision_cotizacion_app import (
    crear_cotizacion_app, pdf_cotizacion_app, html_cotizacion_app,
)
from .api_perfil_morgillo_app import (
    mi_perfil_morgillo_app, dashboard_vendedor_morgillo_app,
)
urlpatterns += [
    path('mi-perfil/', mi_perfil_morgillo_app, name='app_mi_perfil'),
    path('dashboard-vendedor/', dashboard_vendedor_morgillo_app, name='app_dashboard_vendedor'),
    path('cotizaciones/emitir/', crear_cotizacion_app, name='app_emitir_cotizacion'),
    path('cotizaciones/<int:cotizacion_id>/pdf/', pdf_cotizacion_app, name='app_pdf_cotizacion'),
    path('cotizaciones/<int:cotizacion_id>/html/', html_cotizacion_app, name='app_html_cotizacion'),
]

# Rutas de trazabilidad privada para Morgillo One.
from django.urls import include
urlpatterns += [path("traslados/", include("logistica.urls"))]

# API comercial privada Morgillo One
from django.urls import include
urlpatterns += [path("comercial/", include("ventas_one.urls"))]


# Cierre de backend: stock enriquecido, contenido privado y seguridad de cuenta.
from .api_actualidad_vendedor import actualidad_vendedor_app
from .api_seguridad_vendedor import cerrar_sesion_vendedor_app, cambiar_clave_vendedor_app
urlpatterns += [
    path('actualidad/', actualidad_vendedor_app, name='app_actualidad_vendedor'),
    path('logout/', cerrar_sesion_vendedor_app, name='app_logout_vendedor'),
    path('cambiar-clave/', cambiar_clave_vendedor_app, name='app_cambiar_clave_vendedor'),
]


# MORGILLO_ONE_FLUJOS_INVENTARIO_RUTAS_V1
from .api_consultas_vendedor import (
    historial_cotizaciones, detalle_cotizacion_vendedor,
    catalogo_filtrado, detalle_unidad, movimientos_stock,
)
from ventas_one.auth_recuperacion import solicitar_recuperacion, confirmar_recuperacion
urlpatterns += [
    path('cotizaciones/historial/', historial_cotizaciones, name='app_historial_proformas'),
    path('cotizaciones/<int:pk>/detalle-app/', detalle_cotizacion_vendedor, name='app_detalle_proforma'),
    path('catalogo/filtros/', catalogo_filtrado, name='app_catalogo_filtrado'),
    path('stock/unidades/<int:pk>/', detalle_unidad, name='app_unidad_detalle'),
    path('stock/movimientos/', movimientos_stock, name='app_stock_movimientos'),
    path('recuperacion/solicitar/', solicitar_recuperacion, name='app_recuperar_solicitar'),
    path('recuperacion/confirmar/', confirmar_recuperacion, name='app_recuperar_confirmar'),
]
