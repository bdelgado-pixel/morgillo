
from django.contrib import admin
from django.urls import path
from content import views, metrics

urlpatterns = [
    path("api/metrics/", metrics.collect),
    path("admin/", admin.site.urls),

    path("api/content/", views.content),

    path("api/campaigns/", views.campaigns),
    path("api/locations/", views.locations),

    path(
        "api/media/<uuid:asset_id>/",
        views.media
    ),

    path("api/health/", views.health),

    # Nuevos clientes interesados
    path(
        "api/interesados/",
        views.registrar_interesado
    ),
]
