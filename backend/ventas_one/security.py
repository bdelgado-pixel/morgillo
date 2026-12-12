from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404


def gerente(u):
    return bool(u and u.is_authenticated and u.is_active and (u.is_superuser or (u.is_staff and u.groups.filter(name='Administrador_App').exists())))


def vendedor(u):
    return bool(u and u.is_authenticated and u.is_active and u.groups.filter(name='Vendedor').exists())


def autorizado(u):
    return gerente(u) or vendedor(u)


def sede_de(u):
    from inventario.usuarios import PerfilMorgillo
    return PerfilMorgillo.objects.filter(usuario=u).values_list('sede_id', flat=True).first()


def propietario_para(u, datos):
    if gerente(u):
        pk = datos.get('vendedor_id', u.pk)
        target = get_object_or_404(get_user_model().objects.filter(is_active=True, groups__name='Vendedor'), pk=pk)
        return target
    if 'vendedor_id' in datos and str(datos['vendedor_id']) != str(u.pk):
        raise ValueError('No puedes asignar registros a otro vendedor.')
    return u


def visibles(qs, u):
    return qs if gerente(u) else qs.filter(vendedor=u)
