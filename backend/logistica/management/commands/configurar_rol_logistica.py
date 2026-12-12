from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Otorga acceso a trazabilidad para los roles Morgillo autorizados."

    @transaction.atomic
    def handle(self, *args, **options):
        admin, _ = Group.objects.get_or_create(name="Administrador_App")
        vendedor, _ = Group.objects.get_or_create(name="Vendedor")
        permisos_admin = [
            "view_traslado", "add_traslado", "change_traslado",
            "aprobar_traslado", "verificar_guia_traslado",
            "despachar_traslado", "recibir_traslado", "ver_todos_traslados",
            "view_lineatraslado", "view_documentotraslado", "view_eventotraslado",
        ]
        permisos = Permission.objects.filter(
            content_type__app_label="logistica", codename__in=permisos_admin
        )
        if permisos.count() != len(permisos_admin):
            raise CommandError("No estan todos los permisos. Ejecuta migrate primero.")
        admin.permissions.add(*permisos)
        p = Permission.objects.get(
            content_type__app_label="logistica", codename="view_traslado"
        )
        vendedor.permissions.add(p)
        self.stdout.write(self.style.SUCCESS(
            "Administrador_App puede gestionar traslados; Vendedor: consulta limitada a su sede."
        ))
