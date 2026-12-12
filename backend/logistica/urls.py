from django.urls import path
from . import api

urlpatterns = [
    path("", api.lista_y_crear, name="logistica_lista_crear"),
    path("<int:pk>/", api.detalle, name="logistica_detalle"),
    path("<int:pk>/documentos/", api.subir_documento, name="logistica_adjunto"),
    path("<int:pk>/documentos/<int:documento_id>/", api.descargar_documento, name="logistica_descarga"),
    path("<int:pk>/<str:nombre>/", api.accion, name="logistica_accion"),
]
