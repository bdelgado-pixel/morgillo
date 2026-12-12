from django.urls import path
from . import api

urlpatterns = [
    path('clientes/', api.clientes),
    path('clientes/<int:pk>/', api.cliente_detalle),
    path('clientes/<int:pk>/archivar/', api.cliente_archivar),
    path('oportunidades/', api.oportunidades),
    path('oportunidades/<int:pk>/', api.oportunidad_detalle),
    path('oportunidades/<int:pk>/<str:accion>/', api.oportunidad_estado),
    path('agenda/', api.agenda),
    path('agenda/<int:pk>/completar/', api.agenda_completar),
    path('metas/', api.metas),
    path('descuentos/', api.descuentos),
    path('descuentos/<int:pk>/resolver/', api.resolver_descuento),
    path('avisos/', api.avisos),
    path('resultados/', api.resultados),
]


# MORGILLO_ONE_FLUJOS_RUTAS_V1
from . import api_flujos
urlpatterns += [
    path('clientes/<int:pk>/ficha/', api_flujos.ficha_cliente, name='crm_ficha'),
    path('clientes/<int:pk>/historial/', api_flujos.timeline_cliente, name='crm_historial'),
    path('clientes/<int:pk>/cotizar/', api_flujos.cotizar_cliente, name='crm_cotizar'),
    path('notificaciones/', api_flujos.notificaciones, name='crm_notificaciones'),
    path('notificaciones/<int:pk>/leer/', api_flujos.notificacion_leer, name='crm_notificacion_leer'),
    path('perfil-datos/', api_flujos.perfil_datos, name='crm_perfil_datos'),
    path('preferencias/', api_flujos.preferencias, name='crm_preferencias'),
    path('resultados/serie/', api_flujos.serie_resultados, name='crm_serie'),
]
