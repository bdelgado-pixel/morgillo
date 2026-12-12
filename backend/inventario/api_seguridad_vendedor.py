"""Cierre de sesion y cambio de clave con revocacion del token actual."""
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response


def _response(data, status=200):
    r = Response(data, status=status)
    r['Cache-Control'] = 'private, no-store'
    return r


@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def cerrar_sesion_vendedor_app(request):
    Token.objects.filter(user=request.user).delete()
    return _response({'ok': True, 'mensaje': 'Sesion cerrada. Token revocado.'})


@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def cambiar_clave_vendedor_app(request):
    actual = request.data.get('clave_actual')
    nueva = request.data.get('clave_nueva')
    if not isinstance(actual, str) or not isinstance(nueva, str):
        return _response({'detalle': 'Indica clave_actual y clave_nueva.'}, 400)
    if len(nueva) > 128 or not request.user.check_password(actual):
        return _response({'detalle': 'Contraseña actual incorrecta o nueva contraseña invalida.'}, 400)
    if actual == nueva:
        return _response({'detalle': 'La contraseña nueva debe ser diferente.'}, 400)
    try:
        validate_password(nueva, user=request.user)
    except ValidationError as e:
        return _response({'errores': e.messages}, 400)
    with transaction.atomic():
        request.user.set_password(nueva)
        request.user.save(update_fields=['password'])
        Token.objects.filter(user=request.user).delete()
    return _response({'ok': True, 'reingresar': True})
