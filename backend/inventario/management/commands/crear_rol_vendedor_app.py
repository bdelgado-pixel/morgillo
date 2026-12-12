from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

PERMISOS = {
    "content": ["view_product"],
    "inventario": [
        "view_unidadmaquinaria",
        "view_stockimplemento",
        "consultar_precio_app",
        "emitir_cotizacion_app",
    ],
}


class Command(BaseCommand):
    help = "Configura el rol de vendedores de Morgillo One"

    @transaction.atomic
    def handle(self, *args, **options):
        permisos = []

        for aplicacion, codigos in PERMISOS.items():
            for codigo in codigos:
                permiso = Permission.objects.filter(
                    content_type__app_label=aplicacion,
                    codename=codigo,
                ).first()

                if permiso is None:
                    raise CommandError(
                        f"Permiso inexistente: {aplicacion}.{codigo}"
                    )

                permisos.append(permiso)

        grupo, creado = Group.objects.get_or_create(
            name="Vendedor_App"
        )

        actuales = set(
            grupo.permissions.values_list("pk", flat=True)
        )
        autorizados = {permiso.pk for permiso in permisos}

        if actuales - autorizados:
            raise CommandError(
                "El grupo existente tiene permisos adicionales. "
                "Revisarlos antes de modificarlo."
            )

        grupo.permissions.set(permisos)

        self.stdout.write(
            self.style.SUCCESS(
                f"Vendedor_App configurado con "
                f"{len(permisos)} permisos."
            )
        )