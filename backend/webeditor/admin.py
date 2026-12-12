from django.contrib import admin
from .models import ContenidoPagina


@admin.register(ContenidoPagina)
class ContenidoPaginaAdmin(admin.ModelAdmin):

    list_display = (
        "nombre",
        "pagina",
        "clave",
        "publicado",
        "orden",
        "actualizado",
    )

    list_filter = ("pagina", "publicado")

    search_fields = (
        "nombre", "clave", "titulo", "texto"
    )

    autocomplete_fields = ("imagen", "miniatura")

    list_editable = ("orden",)

    readonly_fields = ("actualizado",)

    fieldsets = (
        ("Ubicacion en la web", {
            "fields": ("pagina", "clave", "nombre", "orden")
        }),
        ("Textos editables", {
            "fields": ("titulo", "subtitulo", "texto")
        }),
        ("Fotografias", {
            "fields": ("imagen", "miniatura")
        }),
        ("Videos", {
            "fields": ("video_archivo", "video_ruta")
        }),
        ("Botones", {
            "fields": ("boton_texto", "boton_enlace")
        }),
        ("Publicacion", {
            "fields": ("publicado", "actualizado")
        }),
    )
    change_list_template = "admin/webeditor/contenidopagina/change_list.html"

    def changelist_view(self, request, extra_context=None):
        from urllib.parse import urlencode
        from django.urls import reverse
        from content.models import SiteSettings

        if not self.has_view_or_change_permission(request):
            return super().changelist_view(request, extra_context)

        base = (
            SiteSettings.objects.values_list("url", flat=True).first()
            or "http://localhost:3000"
        ).rstrip("/")

        archivos = [
            ("Inicio", "Video de portada Kubota", "inicio-video-kubota",
             "video", "/videos/kubota-campo.mp4", "/videos/kubota-poster.webp"),
            ("Inicio", "Video de portada Kobelco", "inicio-video-kobelco",
             "video", "/videos/kobelco-campo.mp4", "/videos/kobelco-poster.webp"),
            ("Inicio", "Video de portada Bull", "inicio-video-bull",
             "video", "/videos/bull-campo.mp4", "/videos/bull-poster.webp"),
            ("Empresa", "Fotografia de arrozales", "empresa-arrozales",
             "imagen", "/images/company/arrozales-morgillo.webp", ""),
            ("Empresa", "Entrega de excavadora", "empresa-entrega",
             "imagen", "/images/company/entrega-excavadora-morgillo.webp", ""),
            ("Empresa", "Servicio tecnico", "empresa-servicio",
             "imagen", "/images/company/servicio-tecnico-morgillo.webp", ""),
            ("Empresa", "Maquinaria Morgillo", "empresa-maquinaria",
             "imagen", "/images/company/maquinaria-morgillo.webp", ""),
            ("Servicios", "Imagen de servicio tecnico", "servicios-tecnico",
             "imagen", "/images/company/servicio-tecnico-morgillo.webp", ""),
            ("Contacto", "Video como llegar", "contacto-como-llegar",
             "video", "/videos/como-llegar-tarapoto.mp4",
             "/videos/como-llegar-tarapoto.webp"),
        ]

        registros = {
            r.clave: r for r in self.model.objects.filter(
                clave__in=[item[2] for item in archivos]
            )
        }

        def url_publica(ruta):
            if ruta.startswith(("http://", "https://")):
                return ruta
            return base + "/" + ruta.lstrip("/")

        cards = []

        for pagina, nombre, clave, tipo, ruta, poster in archivos:
            registro = registros.get(clave)
            origen = url_publica(ruta)

            if registro and tipo == "video":
                if registro.video_archivo:
                    origen = request.build_absolute_uri(
                        registro.video_archivo.url
                    )
                elif registro.video_ruta:
                    origen = url_publica(registro.video_ruta)

            if registro and tipo == "imagen" and registro.imagen_id:
                origen = request.build_absolute_uri(
                    f"/api/media/{registro.imagen_id}/"
                )

            enlace = None
            if tipo == "video":
                if registro:
                    enlace = reverse(
                        "admin:webeditor_contenidopagina_change",
                        args=[registro.pk]
                    )
                else:
                    enlace = reverse(
                        "admin:webeditor_contenidopagina_add"
                    ) + "?" + urlencode({
                        "pagina": pagina.lower(),
                        "clave": clave,
                        "nombre": nombre,
                        "video_ruta": ruta,
                    })

            cards.append({
                "pagina": pagina,
                "nombre": nombre,
                "tipo": tipo,
                "origen": origen,
                "poster": url_publica(poster) if poster else "",
                "enlace": enlace,
                "publicado": bool(registro and registro.publicado),
            })

        contexto = dict(extra_context or {})
        contexto["cms_visual_cards"] = cards
        return super().changelist_view(request, extra_context=contexto)

# Galeria de imagenes y videos existentes en la web
from . import visual_admin
