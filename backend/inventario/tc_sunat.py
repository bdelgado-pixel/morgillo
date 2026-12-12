from django.db import models


class RegistroTipoCambioSunatApp(models.Model):
    fecha_sunat = models.DateField(unique=True)
    venta_sunat = models.DecimalField(
        max_digits=7, decimal_places=3
    )
    valor_morgillo = models.DecimalField(
        max_digits=7, decimal_places=2
    )
    consultado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha_sunat"]

    def __str__(self):
        return (
            f"{self.fecha_sunat}: "
            f"SUNAT {self.venta_sunat} / "
            f"Morgillo {self.valor_morgillo}"
        )