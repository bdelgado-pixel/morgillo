from django.conf import settings
from django.contrib.auth.models import User
from django.db import models


class CuentaVendedor(User):
    class Meta:
        proxy = True
        verbose_name = "Cuenta de vendedor"
        verbose_name_plural = "Cuentas de vendedores"

class PerfilMorgillo(models.Model):
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="perfil_morgillo",
    )
    sede = models.ForeignKey(
        "content.Branch",
        on_delete=models.PROTECT,
        related_name="perfiles_morgillo",
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "Perfil Morgillo"
        verbose_name_plural = "Perfiles Morgillo"
