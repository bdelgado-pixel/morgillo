from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


PERMISOS = {
    "content": ("view_product",),
    "inventario": (
        "view_unidadmaquinaria",
        "view_stockimplemento",
        "view_precioapp",
        "consultar_precio_app",
        "view_cotizacionapp",
        "emitir_cotizacion_app",
    ),
}


class Command(BaseCommand):
    help = "Configura el rol Vendedor para Morgillo One"

    @transaction.atomic
    def handle(self, *args, **options):
        permisos = []

        for app, codigos in PERMISOS.items():
            for codigo in codigos:
                try:
                    permiso = Permission.objects.get(
                        content_type__app_label=app,
                        codename=codigo,
                    )
                except Permission.DoesNotExist:
                    raise CommandError(
                        f"Falta el permiso {app}.{codigo}"
                    )
                permisos.append(permiso)

        grupo, _ = Group.objects.get_or_create(
            name="Vendedor"
        )
        grupo.permissions.set(permisos)

        self.stdout.write(
            self.style.SUCCESS(
                f"Rol Vendedor configurado: "
                f"{len(permisos)} permisos."
            )
        )