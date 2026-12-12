from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


PERMISOS = {
    "content": [
        "view_product",
    ],
    "inventario": [
        "view_unidadmaquinaria",
        "add_unidadmaquinaria",
        "change_unidadmaquinaria",
        "view_stockimplemento",
        "add_stockimplemento",
        "change_stockimplemento",
        "view_movimientomaquinaria",
        "add_movimientomaquinaria",
        "view_movimientoimplemento",
        "add_movimientoimplemento",
        "view_reservamaquinaria",
        "add_reservamaquinaria",
        "change_reservamaquinaria",
        "view_auditoriaevento",
        "view_cotizacionapp",
        "emitir_cotizacion_app",
        "ver_todas_cotizaciones_app",
        "view_precioapp",
        "consultar_precio_app",
        "gestionar_precio_app",
        "view_solicitudcambioprecio",
        "add_solicitudcambioprecio",
        "view_solicitudajustestock",
        "add_solicitudajustestock",
        "aprobar_ajuste_stock",
    ],
}


class Command(BaseCommand):
    help = "Crea el rol Administrador_App sin permisos de edicion web"

    @transaction.atomic
    def handle(self, *args, **options):
        permisos = []

        for app_label, codigos in PERMISOS.items():
            for codigo in codigos:
                permiso = Permission.objects.filter(
                    content_type__app_label=app_label,
                    codename=codigo,
                ).first()

                if permiso is None:
                    raise CommandError(
                        f"No existe el permiso {app_label}.{codigo}"
                    )

                permisos.append(permiso)

        grupo, creado = Group.objects.get_or_create(
            name="Administrador_App"
        )
        grupo.permissions.set(permisos)

        self.stdout.write(
            self.style.SUCCESS(
                f"Administrador_App configurado con "
                f"{len(permisos)} permisos."
            )
        )
        self.stdout.write(
            "Sin permisos de webeditor, edicion de productos web "
            "ni administracion global de usuarios."
        )