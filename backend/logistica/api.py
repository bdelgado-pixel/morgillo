"""Endpoints privados; ninguna respuesta revela rutas de archivos locales."""
from pathlib import Path

from django.core.exceptions import ObjectDoesNotExist, PermissionDenied, ValidationError
from django.db import IntegrityError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.core.paginator import Paginator
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Traslado, DocumentoTraslado
from . import services


def serializar(t, detalle=False):
    obj = {
        "id": t.pk,
        "codigo": t.codigo,
        "estado": t.estado,
        "guia_estado": t.guia_estado,
        "guia": {"serie": t.guia_serie, "numero": t.guia_numero,
                 "tipo": t.guia_tipo, "ruc_emisor": t.guia_ruc,
                 "verificada_en": t.guia_verificada_en},
        "origen_sede_id": t.sede_origen_id,
        "destino_tipo": t.destino_tipo,
        "destino_sede_id": t.sede_destino_id,
        "destino_nombre": t.destino_nombre,
        "destino_direccion": t.destino_direccion,
        "evento_nombre": t.evento_nombre,
        "retorno_de_id": t.retorno_de_id,
        "responsable_destino": t.responsable_destino,
        "creado_en": t.creado_en,
        "salida_en": t.salida_en,
        "recibido_en": t.recibido_en,
    }
    if detalle:
        obj["lineas"] = [
            {"id": line.pk, "unidad_id": line.unidad_id,
             "stock_id": line.stock_origen_id, "cantidad": line.cantidad}
            for line in t.lineas.all()
        ]
        obj["documentos"] = [
            {"id": doc.pk, "tipo": doc.tipo, "nombre": doc.nombre_original,
             "url_descarga": f"/api/app/traslados/{t.pk}/documentos/{doc.pk}/"}
            for doc in t.documentos.all()
        ]
        obj["historial"] = [
            {"accion": evt.accion, "estado": evt.estado,
             "fecha": evt.fecha, "usuario_id": evt.usuario_id,
             "descripcion": evt.descripcion}
            for evt in t.eventos.all()
        ]
        obj["incidencia"] = t.incidencia
        obj["transportista"] = t.transportista
        obj["placa"] = t.placa
    return obj


def _responder_error(exc):
    if isinstance(exc, PermissionDenied):
        return Response({"detalle": "No autorizado."}, status=403)
    if isinstance(exc, (ObjectDoesNotExist, Http404)):
        return Response({"detalle": "No encontrado."}, status=404)
    if isinstance(exc, IntegrityError):
        return Response({"detalle": "Conflicto: traslado o linea ya registrada."}, status=409)
    if isinstance(exc, ValidationError):
        return Response({"errores": exc.messages}, status=400)
    return Response({"detalle": "Datos invalidos.", "tipo": type(exc).__name__}, status=400)


def _controlado(operacion):
    try:
        return operacion()
    except (PermissionDenied, ObjectDoesNotExist, Http404,
            IntegrityError, ValidationError, KeyError, ValueError, TypeError) as exc:
        return _responder_error(exc)


def _obtener(request, pk):
    return get_object_or_404(services.visible_para(request.user), pk=pk)


@api_view(["GET", "POST"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def lista_y_crear(request):
    if request.method == "GET":
        qs = services.visible_para(request.user)
        if request.query_params.get("unidad_id"):
            try:
                qs = qs.filter(lineas__unidad_id=int(request.query_params["unidad_id"]))
            except ValueError:
                return Response({"detalle": "unidad_id invalido"}, status=400)
        if request.query_params.get("stock_id"):
            try:
                qs = qs.filter(lineas__stock_origen_id=int(request.query_params["stock_id"]))
            except ValueError:
                return Response({"detalle": "stock_id invalido"}, status=400)
        if request.query_params.get("estado"):
            qs = qs.filter(estado=request.query_params["estado"])
        qs = qs.distinct().order_by("-pk")
        pagina = Paginator(qs, 30).get_page(request.query_params.get("page", "1"))
        respuesta = Response({"total": pagina.paginator.count,
                              "pagina": pagina.number,
                              "resultados": [serializar(o) for o in pagina]})
        respuesta["Cache-Control"] = "private, no-store"
        return respuesta
    resultado = _controlado(lambda: services.crear(usuario=request.user, datos=request.data))
    if isinstance(resultado, Response):
        return resultado
    traslado, creado = resultado
    return Response(serializar(traslado, detalle=True), status=201 if creado else 200,
                    headers={"Cache-Control": "no-store"})


@api_view(["GET"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def detalle(request, pk):
    obj = _obtener(request, pk)
    respuesta = Response(serializar(obj, detalle=True))
    respuesta["Cache-Control"] = "private, no-store"
    return respuesta


@api_view(["POST"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def accion(request, pk, nombre):
    t = _obtener(request, pk)
    def ejecutar():
        datos = request.data
        acciones = {
            "aprobar": lambda: services.aprobar(usuario=request.user, pk=t.pk),
            "guia": lambda: services.registrar_guia(usuario=request.user, pk=t.pk, datos=datos),
            "verificar-guia": lambda: services.verificar_guia(
                usuario=request.user, pk=t.pk,
                confirmo_aceptacion=datos.get("confirmo_aceptacion", False),
                fuente=datos.get("fuente", "")),
            "despachar": lambda: services.despachar(
                usuario=request.user, pk=t.pk,
                transportista=datos.get("transportista", ""),
                placa=datos.get("placa", "")),
            "recibir": lambda: services.recibir(
                usuario=request.user, pk=t.pk,
                observaciones=datos.get("observaciones", "")),
            "incidencia": lambda: services.reportar_incidencia(
                usuario=request.user, pk=t.pk,
                descripcion=datos.get("descripcion", "")),
            "resolver-incidencia": lambda: services.resolver_incidencia(
                usuario=request.user, pk=t.pk,
                observacion=datos.get("observacion", "")),
            "cancelar": lambda: services.cancelar(usuario=request.user, pk=t.pk),
            "retorno": lambda: services.crear_retorno(
                usuario=request.user, pk=t.pk,
                sede_destino_id=datos["sede_destino_id"]),
        }
        if nombre not in acciones:
            raise Http404
        return acciones[nombre]()
    resultado = _controlado(ejecutar)
    if isinstance(resultado, Response):
        return resultado
    return Response(serializar(resultado, detalle=True),
                    status=201 if nombre == "retorno" else 200,
                    headers={"Cache-Control": "no-store"})


EXTENSIONES = {
    "gre_pdf": {".pdf"}, "gre_xml": {".xml"},
    "cdr": {".zip", ".xml", ".pdf"},
    "foto_carga": {".jpg", ".jpeg", ".png"},
    "foto_entrega": {".jpg", ".jpeg", ".png"},
    "cargo": {".pdf", ".jpg", ".jpeg", ".png"},
    "otro": {".pdf", ".jpg", ".jpeg", ".png"},
}


def validar_adjunto(tipo, archivo):
    if tipo not in EXTENSIONES:
        raise ValidationError("Tipo de documento invalido.")
    ext = Path(archivo.name).suffix.lower()
    if ext not in EXTENSIONES[tipo]:
        raise ValidationError("La extension no coincide con el tipo de documento.")
    if not (0 < archivo.size <= 12 * 1024 * 1024):
        raise ValidationError("Adjunto vacio o superior a 12 MB.")
    inicio = archivo.read(12)
    archivo.seek(0)
    if ext == ".pdf" and not inicio.startswith(b"%PDF-"):
        raise ValidationError("El adjunto no parece un PDF.")
    if ext == ".zip" and not inicio.startswith((b"PK\x03\x04", b"PK\x05\x06")):
        raise ValidationError("El CDR ZIP no tiene cabecera valida.")
    if ext == ".xml" and not inicio.lstrip().startswith((b"<?xml", b"<")):
        raise ValidationError("El adjunto no parece XML.")
    if ext in (".jpg", ".jpeg") and not inicio.startswith(b"\xff\xd8\xff"):
        raise ValidationError("No parece una fotografia JPEG.")
    if ext == ".png" and not inicio.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValidationError("No parece una fotografia PNG.")


@api_view(["POST"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def subir_documento(request, pk):
    t = _obtener(request, pk)
    def ejecutar():
        services.exigir(request.user, "change_traslado")
        tipo = request.data.get("tipo", "")
        archivo = request.FILES.get("archivo")
        if not archivo:
            raise ValidationError("Adjunta un archivo.")
        validar_adjunto(tipo, archivo)
        desde_guia = tipo in ("gre_pdf", "gre_xml", "cdr")
        if desde_guia and (t.estado not in (Traslado.Estado.SOLICITADO, Traslado.Estado.APROBADO)
                            or t.guia_estado != Traslado.GuiaEstado.REGISTRADA):
            raise ValidationError("No puedes alterar una guia ya verificada o despachada.")
        if tipo == "foto_entrega" and t.estado not in (
            Traslado.Estado.TRANSITO, Traslado.Estado.INCIDENCIA, Traslado.Estado.RECIBIDO
        ):
            raise ValidationError("Foto de recepcion disponible despues de despacho.")
        if t.estado == Traslado.Estado.CANCELADO:
            raise ValidationError("Traslado cancelado.")
        if t.estado == Traslado.Estado.RECIBIDO and tipo != "foto_entrega":
            raise ValidationError("No se admiten mas documentos de ese tipo.")
        return DocumentoTraslado.objects.create(
            traslado=t, tipo=tipo, archivo=archivo,
            nombre_original=Path(archivo.name).name[:200], subido_por=request.user
        )
    resultado = _controlado(ejecutar)
    if isinstance(resultado, Response):
        return resultado
    return Response({"id": resultado.pk, "tipo": resultado.tipo, "mensaje": "Adjunto privado registrado."},
                    status=201, headers={"Cache-Control": "no-store"})


@api_view(["GET"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def descargar_documento(request, pk, documento_id):
    traslado = _obtener(request, pk)
    documento = get_object_or_404(DocumentoTraslado, traslado=traslado, pk=documento_id)
    try:
        contenido = documento.archivo.open("rb")
    except (OSError, FileNotFoundError):
        raise Http404
    respuesta = FileResponse(contenido, as_attachment=True, filename=documento.nombre_original,
                             content_type="application/octet-stream")
    respuesta["Cache-Control"] = "private, no-store"
    respuesta["X-Content-Type-Options"] = "nosniff"
    return respuesta
