from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models


class CodigoVendedorApp(models.Model):
    vendedor = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="codigo_vendedor_app",
    )
    codigo = models.CharField(
        max_length=3,
        unique=True,
        validators=[
            RegexValidator(
                regex=r"^[0-9]{3}$",
                message="El codigo debe tener 3 digitos.",
            )
        ],
    )
    activo = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.codigo} - {self.vendedor_id}"


class CorrelativoProformaApp(models.Model):
    vendedor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
    )
    anio = models.PositiveSmallIntegerField()
    ultimo = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["vendedor", "anio"],
                name="correlativo_vendedor_anio_unico",
            )
        ]

    def __str__(self):
        return f"{self.vendedor_id}-{self.anio}: {self.ultimo}"