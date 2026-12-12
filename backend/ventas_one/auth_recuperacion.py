"""Recuperacion de contraseña por email con token de un solo uso de Django.
Requiere MORGILLO_ONE_RESET_URL y SMTP real en produccion.
"""
import logging
import os
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.decorators import (api_view, authentication_classes,
                                       permission_classes, throttle_classes)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

logger = logging.getLogger(__name__)


class RecuperacionThrottle(AnonRateThrottle):
    rate = '3/hour'


def respuesta(datos, status=200):
    r = Response(datos, status=status)
    r['Cache-Control'] = 'no-store'
    return r


def configurado():
    url = os.environ.get('MORGILLO_ONE_RESET_URL', '').strip()
    backend = getattr(settings, 'EMAIL_BACKEND', '')
    if not url or not (url.startswith('https://') or url.startswith('morgilloone://')):
        return False
    if not settings.DEBUG and any(x in backend for x in ('console.', 'locmem.', 'dummy.')):
        return False
    return True


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([RecuperacionThrottle])
def solicitar_recuperacion(request):
    if not configurado():
        return respuesta({'detalle': 'Recuperacion por correo no configurada.'}, 503)
    email = request.data.get('correo') if hasattr(request.data, 'get') else None
    if not isinstance(email, str) or len(email) > 254:
        return respuesta({'detalle': 'Indica correo valido.'}, 400)
    email = email.strip()
    from django.core.validators import validate_email
    try:
        validate_email(email)
    except ValidationError:
        return respuesta({'detalle': 'Indica correo valido.'}, 400)
    # Respuesta identica exista o no exista el correo (sin enumeracion de usuarios).
    U = get_user_model()
    for usuario in U.objects.filter(email__iexact=email, is_active=True):
        if not usuario.has_usable_password():
            continue
        try:
            uid = urlsafe_base64_encode(force_bytes(usuario.pk))
            token = default_token_generator.make_token(usuario)
            url = os.environ['MORGILLO_ONE_RESET_URL'].strip()
            sep = '&' if '?' in url else '?'
            url = url + sep + urlencode({'uid': uid, 'token': token})
            send_mail('Recuperar acceso a Morgillo One',
                      'Solicitaste restablecer tu contraseña. Abre este enlace:\n'
                      + url + '\nSi no lo solicitaste, ignora este mensaje.',
                      settings.DEFAULT_FROM_EMAIL, [usuario.email], fail_silently=False)
        except Exception:
            # No filtrar al atacante si existe un correo o si fallo SMTP.
            logger.exception('Error al enviar recuperacion Morgillo One')
    return respuesta({'ok': True, 'mensaje': 'Si el correo pertenece a una cuenta activa, recibiras instrucciones.'})


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([RecuperacionThrottle])
def confirmar_recuperacion(request):
    if not hasattr(request.data, 'get'):
        return respuesta({'detalle': 'Datos invalidos.'}, 400)
    uid = request.data.get('uid')
    token = request.data.get('token')
    nueva = request.data.get('clave_nueva')
    if not all(isinstance(x, str) for x in (uid, token, nueva)) or len(nueva) > 128 or len(token) > 200 or len(uid) > 100:
        return respuesta({'detalle': 'Solicitud invalida.'}, 400)
    try:
        pk = force_str(urlsafe_base64_decode(uid))
        user = get_user_model().objects.get(pk=pk, is_active=True)
    except (TypeError, ValueError, OverflowError, UnicodeDecodeError, get_user_model().DoesNotExist):
        return respuesta({'detalle': 'Enlace invalido o vencido.'}, 400)
    if not default_token_generator.check_token(user, token):
        return respuesta({'detalle': 'Enlace invalido o vencido.'}, 400)
    try:
        validate_password(nueva, user=user)
    except ValidationError as exc:
        return respuesta({'errores': exc.messages}, 400)
    with transaction.atomic():
        # Verificar nuevamente dentro de transaccion.
        user = get_user_model().objects.select_for_update().get(pk=user.pk)
        if not default_token_generator.check_token(user, token):
            return respuesta({'detalle': 'Enlace invalido o vencido.'}, 400)
        user.set_password(nueva)
        user.save(update_fields=['password'])
        Token.objects.filter(user=user).delete()
    return respuesta({'ok': True, 'reingresar': True})
