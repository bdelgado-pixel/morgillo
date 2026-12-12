from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User, Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ImproperlyConfigured


ROLES_MORGILLO = (
    "Administrador_App",
    "Vendedor",
    "Tecnico",
    "Cliente",
)


class CrearCuentaMorgilloForm(forms.ModelForm):
    clave = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput,
        strip=False,
    )

    rol = forms.ModelChoiceField(
        queryset=Group.objects.none(),
        label="Rol en Morgillo One",
        empty_label="Selecciona un rol",
    )

    class Meta:
        model = User
        fields = ("username",)
        labels = {
            "username": "Nombre de usuario",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["rol"].queryset = Group.objects.filter(
            name__in=ROLES_MORGILLO
        ).order_by("name")

    def clean_clave(self):
        clave = self.cleaned_data["clave"]
        usuario = User(
            username=self.cleaned_data.get("username", "")
        )
        validate_password(clave, usuario)
        return clave

    def save(self, commit=True):
        usuario = super().save(commit=False)
        usuario.set_password(self.cleaned_data["clave"])

        if commit:
            usuario.save()

        return usuario



class EditarCuentaMorgilloForm(forms.ModelForm):
    rol = forms.ModelChoiceField(
        queryset=Group.objects.none(),
        label="Rol en Morgillo One",
        required=False,
        empty_label="Sin rol Morgillo",
    )

    nueva_clave = forms.CharField(
        label="Nueva contrase?a (opcional)",
        help_text="D?jala vac?a para conservar la contrase?a actual.",
        widget=forms.PasswordInput,
        required=False,
        strip=False,
    )

    class Meta:
        model = User
        fields = ("username", "is_active")
        labels = {
            "username": "Nombre de usuario",
            "is_active": "Cuenta activa",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["rol"].queryset = Group.objects.filter(
            name__in=ROLES_MORGILLO
        ).order_by("name")

        if self.instance.pk:
            self.fields["rol"].initial = (
                self.instance.groups.filter(
                    name__in=ROLES_MORGILLO
                ).first()
            )

    def clean_nueva_clave(self):
        clave = self.cleaned_data.get("nueva_clave")

        if clave:
            usuario = User(
                username=self.cleaned_data.get(
                    "username", self.instance.username
                )
            )
            validate_password(clave, usuario)

        return clave


class UsuarioMorgilloAdmin(UserAdmin):
    add_form = CrearCuentaMorgilloForm
    form = EditarCuentaMorgilloForm

    fieldsets = (
        (
            "Editar cuenta Morgillo One",
            {
                "fields": (
                    "username",
                    "nueva_clave",
                    "rol",
                    "is_active",
                ),
            },
        ),
    )

    def has_view_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_superuser

    add_fieldsets = (
        (
            "Crear cuenta Morgillo One",
            {
                "fields": (
                    "username",
                    "clave",
                    "rol",
                ),
            },
        ),
    )

    list_display = UserAdmin.list_display + (
        "rol_morgillo",
    )

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related(
            "groups"
        )

    @admin.display(description="Rol Morgillo One")
    def rol_morgillo(self, obj):
        nombres = [
            grupo.name
            for grupo in obj.groups.all()
            if grupo.name in ROLES_MORGILLO
        ]
        return ", ".join(nombres) or "Sin rol Morgillo"

    def has_add_permission(self, request):
        return request.user.is_active and request.user.is_superuser

    def save_model(self, request, obj, form, change):
        rol = form.cleaned_data.get("rol")

        if not change:
            obj.is_staff = rol.name == "Administrador_App"
            obj.is_superuser = False
            obj.is_active = True
        else:
            nueva_clave = form.cleaned_data.get("nueva_clave")

            if nueva_clave:
                obj.set_password(nueva_clave)

            if not obj.is_superuser:
                tenia_rol = obj.groups.filter(
                    name__in=ROLES_MORGILLO
                ).exists()

                if rol is not None or tenia_rol:
                    obj.is_staff = (
                        rol is not None
                        and rol.name == "Administrador_App"
                    )

        super().save_model(request, obj, form, change)

        if change:
            grupos_anteriores = Group.objects.filter(
                name__in=ROLES_MORGILLO
            )
            obj.groups.remove(*grupos_anteriores)

        if rol is not None:
            obj.groups.add(rol)


registro_actual = admin.site._registry.get(User)

if registro_actual is not None:
    if type(registro_actual) is not UserAdmin:
        raise ImproperlyConfigured(
            "Existe un administrador de usuarios "
            "personalizado. Revisar antes de reemplazarlo."
        )
    admin.site.unregister(User)

admin.site.register(User, UsuarioMorgilloAdmin)