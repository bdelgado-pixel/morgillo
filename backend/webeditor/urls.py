from django.urls import path
from . import views

app_name = 'webeditor'

urlpatterns = [
    path('', views.paginas, name='paginas'),
    path('video/<slug:clave>/', views.video, name='video'),
]

from . import visual_views
urlpatterns += [
    path('archivos/', visual_views.listado, name='archivos'),
    path('archivo/<int:pk>/', visual_views.publicado, name='archivo_visual'),
]
