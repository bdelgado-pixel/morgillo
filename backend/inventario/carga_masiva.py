import csv
import io

from django import forms
from django.contrib import messages
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.db.models.functions import Lower
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import reverse

from content.models import Product, Branch
from .models import UnidadMaquinaria


class CargaMasivaForm(forms.Form):
    producto = forms.ModelChoiceField(
        label="Modelo de maquinaria",
        queryset=Product.objects.exclude(
            category__slug="implementos"
        ).order_by("name"),
    )
    sede = forms.ModelChoiceField(
        label="Sede",
        queryset=Branch.objects.order_by("name"),
    )
    cantidad = forms.IntegerField(
        label="Cantidad de maquinas",
        min_value=1, max_value=500,
    )
    series = forms.CharField(
        label="Opcion A: pegar series desde Excel",
        required=False,
        widget=forms.Textarea(attrs={
            "rows": 8,
            "placeholder": "SERIE-001\nSERIE-002\nSERIE-003",
        }),
    )
    archivo = forms.FileField(
        label="Opcion B: importar Excel o CSV",
        required=False,
    )

    def clean(self):
        datos = super().clean()
        pegadas = bool((datos.get("series") or "").strip())
        archivo = bool(datos.get("archivo"))
        if pegadas == archivo:
            raise forms.ValidationError(
                "Elige una opcion: pegar series O importar archivo."
            )
        return datos


def obtener_series(datos):
    archivo = datos.get("archivo")

    if archivo:
        if archivo.size > 3 * 1024 * 1024:
            raise ValidationError("El archivo supera los 3 MB.")

        nombre = archivo.name.lower()

        if nombre.endswith(".xlsx"):
            from openpyxl import load_workbook
            try:
                libro = load_workbook(
                    archivo, read_only=True, data_only=True
                )
                try:
                    valores = [
                        fila[0] for fila in libro.active.iter_rows(
                            min_col=1, max_col=1, values_only=True
                        )
                    ]
                finally:
                    libro.close()
            except Exception:
                raise ValidationError("No se pudo leer el Excel XLSX.")

        elif nombre.endswith(".csv"):
            contenido = archivo.read()
            try:
                texto = contenido.decode("utf-8-sig")
            except UnicodeDecodeError:
                texto = contenido.decode("cp1252")

            primera = texto.splitlines()[0] if texto.splitlines() else ""
            separador = ";" if primera.count(";") > primera.count(",") else ","
            valores = [
                fila[0] for fila in csv.reader(
                    io.StringIO(texto), delimiter=separador
                ) if fila
            ]
        else:
            raise ValidationError("Usa archivos XLSX o CSV.")
    else:
        valores = [
            linea.split("\t")[0]
            for linea in datos["series"].splitlines()
        ]

    series = [
        str(valor).strip()
        for valor in valores
        if valor is not None and str(valor).strip()
    ]

    if series and series[0].casefold() in (
        "serie", "serial", "numero de serie",
        "número de serie", "nro serie",
    ):
        series.pop(0)

    return series


def validar(series, cantidad):
    if len(series) != cantidad:
        raise ValidationError(
            f"Indicaste {cantidad} maquinas, "
            f"pero encontramos {len(series)} series."
        )

    if not series or any(len(s) > 120 for s in series):
        raise ValidationError("Hay series vacias o demasiado largas.")

    normalizadas = [s.casefold() for s in series]

    if len(set(normalizadas)) != len(normalizadas):
        raise ValidationError("Hay series repetidas en el listado.")

    existentes = list(
        UnidadMaquinaria.objects.annotate(
            serie_normal=Lower("numero_serie")
        ).filter(
            serie_normal__in=normalizadas
        ).values_list("numero_serie", flat=True)
    )

    if existentes:
        raise ValidationError(
            "Estas series ya existen: " + ", ".join(existentes[:10])
        )


def vista_carga_masiva(model_admin, request):
    if not model_admin.has_add_permission(request):
        raise PermissionDenied

    form = CargaMasivaForm()
    previa = None
    token = None

    if request.method == "POST":
        accion = request.POST.get("accion")

        if accion == "previsualizar":
            form = CargaMasivaForm(request.POST, request.FILES)

            if form.is_valid():
                try:
                    datos = form.cleaned_data
                    series = obtener_series(datos)
                    validar(series, datos["cantidad"])

                    previa = {
                        "producto": datos["producto"],
                        "sede": datos["sede"],
                        "cantidad": datos["cantidad"],
                        "series": series,
                    }

                    token = signing.dumps({
                        "usuario": request.user.pk,
                        "producto": datos["producto"].pk,
                        "sede": datos["sede"].pk,
                        "cantidad": datos["cantidad"],
                        "series": series,
                    }, salt="morgillo-masiva-v2")

                except ValidationError as error:
                    form.add_error(None, error)

        elif accion == "confirmar":
            try:
                datos = signing.loads(
                    request.POST.get("token", ""),
                    salt="morgillo-masiva-v2",
                    max_age=1200,
                )

                if datos["usuario"] != request.user.pk:
                    raise ValidationError("Usuario incorrecto.")

                with transaction.atomic():
                    producto = Product.objects.exclude(
                        category__slug="implementos"
                    ).get(pk=datos["producto"])

                    sede = Branch.objects.get(pk=datos["sede"])
                    series = datos["series"]
                    validar(series, datos["cantidad"])

                    UnidadMaquinaria.objects.bulk_create([
                        UnidadMaquinaria(
                            producto=producto,
                            sede=sede,
                            numero_serie=serie,
                            estado=UnidadMaquinaria.Estado.DISPONIBLE,
                            origen=UnidadMaquinaria.Origen.COMPRA,
                        )
                        for serie in series
                    ], batch_size=200)

                messages.success(
                    request,
                    f"Se registraron {len(series)} maquinas "
                    f"en {sede} correctamente."
                )
                return redirect(
                    reverse("admin:inventario_unidadmaquinaria_changelist")
                )

            except (
                signing.BadSignature, ValidationError,
                Product.DoesNotExist, Branch.DoesNotExist,
                IntegrityError, KeyError, TypeError,
            ):
                messages.error(
                    request,
                    "No se guardo el lote. Revisa las series "
                    "y vuelve a previsualizar."
                )
                return redirect(
                    reverse("admin:inventario_unidadmaquinaria_carga_masiva")
                )

    contexto = {
        **model_admin.admin_site.each_context(request),
        "title": "Registrar varias maquinas",
        "opts": model_admin.model._meta,
        "form": form,
        "previa": previa,
        "token": token,
    }

    return TemplateResponse(
        request,
        "admin/inventario/unidadmaquinaria/carga_masiva_v2.html",
        contexto,
    )