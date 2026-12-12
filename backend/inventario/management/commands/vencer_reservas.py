from django.core.management.base import BaseCommand, CommandError
from django.core.exceptions import ValidationError
from django.utils import timezone

from inventario.reservas import ReservaMaquinaria
from inventario.servicios_reservas import cerrar_reserva


class Command(BaseCommand):
    help = "Libera automaticamente las reservas vencidas."

    def handle(self, *args, **options):
        pendientes = list(
            ReservaMaquinaria.objects.filter(
                estado="activa",
                fecha_vencimiento__lte=timezone.now(),
            ).values_list("pk", flat=True)
        )

        liberadas = 0
        errores = 0

        for pk in pendientes:
            try:
                if cerrar_reserva(pk, "vencida"):
                    liberadas += 1
            except ValidationError as error:
                errores += 1
                self.stderr.write(f"Reserva {pk}: {error}")

        self.stdout.write(
            f"Reservas liberadas: {liberadas}. Errores: {errores}."
        )

        if errores:
            raise CommandError(
                "Algunas reservas requieren revision."
            )