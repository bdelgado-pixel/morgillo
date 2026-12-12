from datetime import datetime
from zoneinfo import ZoneInfo

from django.core.management.base import BaseCommand, CommandError

from inventario.servicio_tc_sunat import (
    validar_respuesta,
    consultar_proveedor,
    guardar_actualizacion,
)


class Command(BaseCommand):
    help = "Actualiza automaticamente el dolar Morgillo."

    def add_arguments(self, parser):
        parser.add_argument(
            "--aplicar",
            action="store_true",
            help="Consulta la API y actualiza la base.",
        )

    def handle(self, *args, **options):
        if not options["aplicar"]:
            hoy = datetime.now(
                ZoneInfo("America/Lima")
            ).date()

            fecha, venta, morgillo = validar_respuesta({
                "fecha": hoy.isoformat(),
                "fuente": "sunat",
                "moneda": "USD",
                "venta": "3.404",
            })

            self.stdout.write(
                f"SIMULACION: SUNAT S/ {venta} "
                f"+ 0.050 = MORGILLO S/ {morgillo}"
            )
            self.stdout.write(
                "Sin consultas externas ni cambios en la base."
            )
            return

        try:
            datos = consultar_proveedor()
            resultado = guardar_actualizacion(datos)
        except Exception as error:
            raise CommandError(
                f"Actualizacion no realizada: {error}"
            ) from error

        self.stdout.write(
            self.style.SUCCESS(
                f"SUNAT {resultado['fecha']}: "
                f"S/ {resultado['sunat']} | "
                f"MORGILLO S/ {resultado['morgillo']} | "
                f"Actualizado: {resultado['actualizado']}"
            )
        )