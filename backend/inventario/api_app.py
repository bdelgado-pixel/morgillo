from django.core.paginator import Paginator
from django.db.models import Count, Q
from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import (
    api_view, authentication_classes, permission_classes
)
from rest_framework.permissions import (
    AllowAny, BasePermission, IsAuthenticated
)
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from content.models import Product
from .models import UnidadMaquinaria, StockImplemento


class LoginThrottle(AnonRateThrottle):
    rate = "5/min"


class LoginApp(ObtainAuthToken):
    permission_classes = [AllowAny]
    throttle_classes = [LoginThrottle]

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]

        puede_catalogo = user.has_perm("content.view_product")
        puede_maquinaria = user.has_perm(
            "inventario.view_unidadmaquinaria"
        )
        puede_implementos = user.has_perm(
            "inventario.view_stockimplemento"
        )

        if not any([
            puede_catalogo, puede_maquinaria, puede_implementos
        ]):
            return Response(
                {"detalle": "Usuario sin acceso al catalogo o stock."},
                status=status.HTTP_403_FORBIDDEN,
            )

        token, _ = Token.objects.get_or_create(user=user)
        return Response({"token": token.key})


class PuedeVerCatalogo(BasePermission):
    def has_permission(self, request, view):
        return request.user.has_perm("content.view_product")


class PuedeVerStock(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user.has_perm(
                "inventario.view_unidadmaquinaria"
            )
            or request.user.has_perm(
                "inventario.view_stockimplemento"
            )
        )


@api_view(["GET"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated, PuedeVerCatalogo])
def catalogo_app(request):
    productos = Product.objects.select_related(
        "brand", "category"
    ).prefetch_related("gallery").order_by("pk")

    busqueda = (request.query_params.get("q") or "").strip()[:100]
    if busqueda:
        productos = productos.filter(
            Q(name__icontains=busqueda)
            | Q(model__icontains=busqueda)
        )

    paginador = Paginator(productos, 50)
    pagina = paginador.get_page(
        request.query_params.get("page", "1")
    )

    resultados = []

    for producto in pagina:
        foto = next(iter(producto.gallery.all()), None)
        asset_id = getattr(foto, "asset_id", None) if foto else None

        imagen = (
            request.build_absolute_uri(
                f"/api/media/{asset_id}/"
            ) if asset_id else None
        )

        resultados.append({
            "id": producto.pk,
            "nombre": producto.name,
            "modelo": producto.model,
            "marca": producto.brand.name if producto.brand else None,
            "categoria": (
                producto.category.name if producto.category else None
            ),
            "imagen": imagen,
            "publicado": producto.published,
        })

    return Response({
        "total": paginador.count,
        "pagina": pagina.number,
        "paginas": paginador.num_pages,
        "resultados": resultados,
    })


@api_view(["GET"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated, PuedeVerStock])
def stock_app(request):
    maquinaria = []
    implementos = []

    if request.user.has_perm(
        "inventario.view_unidadmaquinaria"
    ):
        maquinaria = list(
            UnidadMaquinaria.objects.filter(
                estado="disponible"
            ).values(
                "producto_id", "sede_id", "sede__name"
            ).annotate(
                cantidad=Count("pk")
            ).order_by("producto_id", "sede_id")
        )

    if request.user.has_perm(
        "inventario.view_stockimplemento"
    ):
        implementos = list(
            StockImplemento.objects.values(
                "producto_id", "sede_id",
                "sede__name", "cantidad"
            ).order_by("producto_id", "sede_id")
        )

    return Response({
        "maquinaria": maquinaria,
        "implementos": implementos,
    })


from .auditoria import AuditoriaEvento


@api_view(["GET"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def auditoria_app(request):
    autorizado = (
        request.user.is_superuser
        or request.user.groups.filter(
            name="Administrador_App"
        ).exists()
    )

    if not autorizado:
        return Response(
            {"detalle": "Sin permiso para consultar auditoria."},
            status=status.HTTP_403_FORBIDDEN,
        )

    eventos = AuditoriaEvento.objects.order_by("-fecha", "-id")

    accion = (request.query_params.get("accion") or "").strip()
    sede = (request.query_params.get("sede") or "").strip()
    usuario = (request.query_params.get("usuario") or "").strip()

    if accion:
        eventos = eventos.filter(accion=accion[:20])
    if sede:
        eventos = eventos.filter(sede__icontains=sede[:100])
    if usuario:
        eventos = eventos.filter(
            actor_usuario__icontains=usuario[:100]
        )

    paginador = Paginator(eventos, 50)
    pagina = paginador.get_page(
        request.query_params.get("page", "1")
    )

    return Response({
        "total": paginador.count,
        "pagina": pagina.number,
        "resultados": [
            {
                "id": evento.pk,
                "usuario": evento.actor_usuario,
                "accion": evento.accion,
                "entidad": evento.entidad,
                "objeto_id": evento.objeto_id,
                "sede": evento.sede,
                "anterior": evento.valor_anterior,
                "nuevo": evento.valor_nuevo,
                "motivo": evento.motivo,
                "fecha": evento.fecha,
            }
            for evento in pagina
        ],
    })