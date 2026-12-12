from django import forms
from django.contrib import admin
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count

from content.models import Branch
from .usuarios import CuentaVendedor, PerfilMorgillo


def puede_administrar_vendedores(request):
    usuario = request.user
    return (
        usuario.is_authenticated
        and usuario.is_active
        and usuario.is_staff
        and (
            usuario.is_superuser
            or usuario.groups.filter(
                name="Administrador_App"
            ).exists()
        )
    )



class CampoSede(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return obj.name


class CrearVendedorForm(forms.ModelForm):
    sede = CampoSede(
        label='Sede',
        queryset=Branch.objects.all().order_by('name'),
    )

    clave = forms.CharField(
        label="Contraseña",
        strip=False,
        widget=forms.PasswordInput,
    )

    class Meta:
        model = CuentaVendedor
        fields = ("username",)
        labels = {"username": "Nombre de usuario"}

    def clean_clave(self):
        clave = self.cleaned_data["clave"]
        usuario = CuentaVendedor(
            username=self.cleaned_data.get("username", "")
        )
        validate_password(clave, usuario)
        return clave


class EditarVendedorForm(forms.ModelForm):
    sede = CampoSede(
        label='Sede',
        queryset=Branch.objects.all().order_by('name'),
    )

    nueva_clave = forms.CharField(
        label="Nueva contraseña (opcional)",
        required=False,
        strip=False,
        widget=forms.PasswordInput,
    )

    class Meta:
        model = CuentaVendedor
        fields = ("username", "is_active")
        labels = {
            "username": "Nombre de usuario",
            "is_active": "Cuenta activa",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance.pk:
            self.fields["sede"].initial = (
                PerfilMorgillo.objects.filter(
                    usuario_id=self.instance.pk
                ).values_list("sede_id", flat=True).first()
            )

    def clean_nueva_clave(self):
        clave = self.cleaned_data.get("nueva_clave")
        if clave:
            usuario = CuentaVendedor(
                username=self.cleaned_data.get(
                    "username", self.instance.username
                )
            )
            validate_password(clave, usuario)
        return clave


@admin.register(CuentaVendedor)
class CuentasVendedoresAdmin(admin.ModelAdmin):
    list_display = ("username", "sede_asignada", "is_active", "date_joined")
    search_fields = ("username",)
    list_filter = ("is_active",)
    ordering = ("username",)

    @admin.display(description="Sede")
    def sede_asignada(self, obj):
        perfil = PerfilMorgillo.objects.select_related(
            "sede"
        ).filter(usuario_id=obj.pk).first()

        if perfil and perfil.sede:
            return perfil.sede.name

        return "Sin sede"

    def get_queryset(self, request):
        return (
            super().get_queryset(request)
            .filter(
                groups__name="Vendedor",
                is_staff=False,
                is_superuser=False,
                user_permissions__isnull=True,
            )
            .annotate(numero_grupos=Count("groups", distinct=True))
            .filter(numero_grupos=1)
            .distinct()
        )

    def get_fieldsets(self, request, obj=None):
        if obj is None:
            return (
                ("Crear cuenta de vendedor", {
                    "fields": ("username", "clave", "sede"),
                }),
            )
        return (
            ("Editar vendedor", {
                "fields": ("username", "nueva_clave", "sede", "is_active"),
            }),
        )

    def get_form(self, request, obj=None, change=False, **kwargs):
        kwargs["form"] = (
            CrearVendedorForm
            if obj is None
            else EditarVendedorForm
        )
        return super().get_form(
            request, obj, change=change, **kwargs
        )

    def has_module_permission(self, request):
        return puede_administrar_vendedores(request)

    def has_add_permission(self, request):
        return puede_administrar_vendedores(request)

    def _es_vendedor(self, obj):
        return (
            obj is not None
            and obj.pk is not None
            and not obj.is_staff
            and not obj.is_superuser
            and obj.groups.count() == 1
            and obj.groups.filter(name="Vendedor").exists()
            and not obj.user_permissions.exists()
        )

    def has_view_permission(self, request, obj=None):
        return (
            puede_administrar_vendedores(request)
            and (obj is None or self._es_vendedor(obj))
        )

    def has_change_permission(self, request, obj=None):
        return self.has_view_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        # Desactivar conserva historial de cotizaciones.
        return False

    @transaction.atomic
    def save_model(self, request, obj, form, change):
        if not puede_administrar_vendedores(request):
            raise PermissionDenied

        if change:
            if not self._es_vendedor(obj):
                raise PermissionDenied

            nueva_clave = form.cleaned_data.get("nueva_clave")
            if nueva_clave:
                obj.set_password(nueva_clave)

            obj.is_staff = False
            obj.is_superuser = False
            obj.save()
            PerfilMorgillo.objects.update_or_create(
                usuario=obj,
                defaults={"sede": form.cleaned_data["sede"]},
            )
            return

        grupo = Group.objects.get(name="Vendedor")

        obj.set_password(form.cleaned_data["clave"])
        obj.is_active = True
        obj.is_staff = False
        obj.is_superuser = False
        obj.save()
        obj.groups.add(grupo)
        PerfilMorgillo.objects.update_or_create(
            usuario=obj,
            defaults={"sede": form.cleaned_data["sede"]},
        )