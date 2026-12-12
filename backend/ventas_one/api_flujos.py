"""Flujo CRM completo, notificaciones y preferencias para Morgillo One.

Endpoints privados; ninguna accion usa vendedor_id del cliente movil.
"""
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction, IntegrityError
from django.db.models import Q, Count, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from inventario.cotizaciones import CotizacionApp
from inventario.servicio_emision_cotizacion_app import emitir_cotizacion
from inventario.pdf_cotizacion_app import RenderizadorPDFNoDisponible
from .models import (ClienteComercial, OportunidadComercial, ActividadComercial,
                     SolicitudDescuento, AvisoComercial, RegistroAuditoriaComercial,
                     LecturaAvisoVendedor, PreferenciasVendedor)
from .serializers import ClienteSerializer, OportunidadSerializer, ActividadSerializer
from .security import autorizado, gerente, sede_de, visibles


def resultado(data, status=200):
    r = Response(data, status=status)
    r['Cache-Control'] = 'private, no-store'
    return r


def parametros_pagina(request, limite_base=25, maximo=50):
    try:
        pagina = int(request.query_params.get('page', '1'))
        limite = int(request.query_params.get('limit', str(limite_base)))
    except (ValueError, TypeError):
        return None
    return (pagina, limite) if 1 <= pagina <= 1000 and 1 <= limite <= maximo else None


def cli_visible(user, pk):
    return get_object_or_404(visibles(ClienteComercial.objects.all(), user), pk=pk, archivado=False)


def citas_cliente(cliente):
    # No enlazar cotizaciones sin documento solo por similitud de nombres.
    vinculadas = Q(pk__in=OportunidadComercial.objects.filter(
        cliente=cliente, cotizacion__isnull=False
    ).values('cotizacion_id'))
    if cliente.documento.strip():
        vinculadas |= Q(cliente_documento=cliente.documento.strip())
    return CotizacionApp.objects.filter(vendedor=cliente.vendedor).filter(vinculadas)


def serializar_cot(c):
    oportunidad = getattr(c, 'oportunidad_comercial', None)
    return {
        'id': c.pk, 'numero': c.numero, 'estado': c.estado,
        'cliente': c.cliente_nombre, 'documento': c.cliente_documento,
        'total_usd': str(c.total), 'zona': c.zona,
        'fecha_emision': c.fecha_emision,
        'oportunidad_id': oportunidad.pk if oportunidad else None,
        'tiene_pdf': bool(c.pdf_emitido),
        'url_pdf': f'/api/app/cotizaciones/{c.pk}/pdf/' if c.pdf_emitido else None,
    }


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def ficha_cliente(request, pk):
    """Resumen integral para una sola pantalla CRM, sin extraer datos de otros vendedores."""
    if not autorizado(request.user):
        return resultado({'detalle': 'No autorizado.'}, 403)
    cli = cli_visible(request.user, pk)
    op_qs = OportunidadComercial.objects.filter(cliente=cli).order_by('-actualizado_en')
    act_qs = ActividadComercial.objects.filter(cliente=cli).order_by('-programada_para')
    descuentos_qs = SolicitudDescuento.objects.filter(cliente=cli).order_by('-pk')
    cots_qs = citas_cliente(cli).order_by('-fecha_emision', '-pk')
    return resultado({
        'cliente': ClienteSerializer(cli).data,
        'resumen': {
            'cotizaciones': cots_qs.count(),
            'oportunidades': op_qs.count(),
            'actividades': act_qs.count(),
            'descuentos': descuentos_qs.count(),
            'cierres_confirmados': op_qs.filter(estado='ganada').count(),
        },
        'cotizaciones_recientes': [serializar_cot(c) for c in cots_qs[:20]],
        'oportunidades_recientes': OportunidadSerializer(op_qs[:20], many=True).data,
        'agenda_reciente': ActividadSerializer(act_qs[:20], many=True).data,
        'descuentos_recientes': [
            {'id': d.pk, 'producto_id': d.producto_id, 'porcentaje': str(d.porcentaje),
             'estado': d.estado, 'cotizacion_aplicada_id': d.cotizacion_aplicada_id,
             'creado_en': d.creado_en}
            for d in descuentos_qs[:20]
        ],
        'nota': 'Los listados completos y paginados se consultan desde los endpoints correspondientes.',
    })


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def timeline_cliente(request, pk):
    if not autorizado(request.user):
        return resultado({'detalle': 'No autorizado.'}, 403)
    cli = cli_visible(request.user, pk)
    pag = parametros_pagina(request)
    if pag is None:
        return resultado({'detalle': 'page o limit invalido.'}, 400)
    pagina, limite = pag
    # Ventana acotada; para historiales mayores cada fuente tiene su listado.
    ventana = min(500, pagina * limite + 25)
    eventos = [{'tipo': 'cliente_registrado', 'fecha': cli.creado_en, 'id': cli.pk,
                'texto': 'Registro del cliente'}]
    for c in citas_cliente(cli).order_by('-fecha_emision')[:ventana]:
        eventos.append({'tipo': 'cotizacion', 'fecha': c.fecha_emision, 'id': c.pk,
                        'numero': c.numero, 'total_usd': str(c.total), 'estado': c.estado})
    for o in OportunidadComercial.objects.filter(cliente=cli).order_by('-actualizado_en')[:ventana]:
        eventos.append({'tipo': 'oportunidad', 'fecha': o.creado_en, 'id': o.pk,
                        'titulo': o.titulo, 'estado': o.estado})
        if o.confirmado_en:
            eventos.append({'tipo': 'cierre_confirmado', 'fecha': o.confirmado_en, 'id': o.pk,
                            'monto_usd': str(o.monto_confirmado or 0)})
    for a in ActividadComercial.objects.filter(cliente=cli).order_by('-creado_en')[:ventana]:
        eventos.append({'tipo': 'actividad', 'fecha': a.creado_en, 'id': a.pk,
                        'actividad': a.tipo, 'texto': a.descripcion,
                        'programada_para': a.programada_para, 'completada_en': a.completada_en})
    for d in SolicitudDescuento.objects.filter(cliente=cli).order_by('-creado_en')[:ventana]:
        eventos.append({'tipo': 'solicitud_descuento', 'fecha': d.creado_en, 'id': d.pk,
                        'estado': d.estado, 'porcentaje': str(d.porcentaje)})
        if d.resuelto_en:
            eventos.append({'tipo': 'resolucion_descuento', 'fecha': d.resuelto_en,
                            'id': d.pk, 'estado': d.estado})
    eventos.sort(key=lambda e: e['fecha'], reverse=True)
    desde = (pagina - 1) * limite
    return resultado({'cliente_id': cli.pk, 'pagina': pagina, 'limite': limite,
                      'resultados': eventos[desde:desde+limite],
                      'hay_mas': len(eventos) > desde + limite,
                      'nota': 'Linea de tiempo reciente; las fuentes completas usan sus respectivas listas.'})


@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def cotizar_cliente(request, pk):
    """Crea o recupera proforma idempotente y liga exactamente una oportunidad."""
    if not autorizado(request.user) or not request.user.has_perm('inventario.emitir_cotizacion_app'):
        return resultado({'detalle': 'Sin permiso para cotizar.'}, 403)
    if not isinstance(request.data, dict):
        return resultado({'detalle': 'Se requiere un objeto JSON.'}, 400)
    cli = cli_visible(request.user, pk)
    if cli.vendedor_id != request.user.pk:
        return resultado({'detalle': 'Solo el asesor propietario puede cotizar su cliente.'}, 403)
    datos = dict(request.data)
    # Nunca tomar los datos del cliente desde el movil: se recuperan del CRM.
    datos['cliente_id'] = cli.pk
    datos['cliente'] = {'nombre': cli.nombre, 'documento': cli.documento,
                        'direccion': cli.direccion, 'telefono': cli.telefono,
                        'atencion': ''}
    titulo = str(datos.pop('titulo_oportunidad', '')).strip()
    marca = str(datos.pop('marca_oportunidad', '')).strip()
    if len(titulo) > 180 or len(marca) > 80:
        return resultado({'detalle': 'Datos de oportunidad demasiado largos.'}, 400)
    try:
        with transaction.atomic():
            cot, creada = emitir_cotizacion(usuario=request.user, datos=datos)
            # El reintento no debe re-vincular una proforma emitida para otro cliente.
            original = (cot.datos_emision or {}).get('cliente', {})
            cliente_id_previo = (cot.datos_emision or {}).get('cliente_id')
            if cliente_id_previo is not None and cliente_id_previo != cli.pk:
                raise DjangoValidationError('Esta clave pertenece a otro cliente CRM.')
            if (original.get('nombre', '').strip().casefold() != cli.nombre.strip().casefold() or
                    (original.get('documento') or '').strip() != cli.documento.strip()):
                raise DjangoValidationError('La clave de solicitud pertenece a otro cliente.')
            # Idempotencia: una sola oportunidad por cotizacion, incluso reintentos.
            opp, opp_creada = OportunidadComercial.objects.get_or_create(
                cotizacion=cot,
                defaults={'vendedor': request.user, 'cliente': cli,
                          'titulo': titulo or f'Cotizacion {cot.numero}', 'marca': marca,
                          'etapa': 'cotizacion'},
            )
            if opp.cliente_id != cli.pk or opp.vendedor_id != request.user.pk:
                raise DjangoValidationError('La clave de solicitud pertenece a otro cliente.')
            if opp_creada:
                RegistroAuditoriaComercial.objects.create(
                    actor=request.user, entidad='oportunidad', objeto_id=opp.pk,
                    accion='cotizacion_vinculada', detalle={'cotizacion_id': cot.pk})
    except DjangoValidationError as e:
        return resultado({'errores': e.messages}, 400)
    except RenderizadorPDFNoDisponible as e:
        return resultado({'detalle': str(e)}, 503)
    except IntegrityError:
        return resultado({'detalle': 'Conflicto al vincular la oportunidad.'}, 409)
    return resultado({'cotizacion': serializar_cot(cot),
                      'oportunidad': OportunidadSerializer(opp).data,
                      'creada': creada}, 201 if creada else 200)


def avisos_visibles(usuario):
    now = timezone.now()
    base = AvisoComercial.objects.filter(publicado=True, visible_desde__lte=now).filter(
        Q(visible_hasta__isnull=True) | Q(visible_hasta__gte=now)
    )
    sede = sede_de(usuario)
    return base.filter(sede__isnull=True) if not sede else base.filter(
        Q(sede__isnull=True) | Q(sede_id=sede))


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def notificaciones(request):
    if not autorizado(request.user):
        return resultado({'detalle': 'No autorizado.'}, 403)
    pag = parametros_pagina(request)
    if pag is None:
        return resultado({'detalle': 'page o limit invalido.'}, 400)
    pagina, limite = pag
    qs = avisos_visibles(request.user).order_by('-visible_desde', '-pk')
    leidas = LecturaAvisoVendedor.objects.filter(vendedor=request.user,
        aviso_id__in=qs.values('pk')).values_list('aviso_id', flat=True)
    leidas_ids = set(leidas)
    if request.query_params.get('solo_no_leidas') == '1':
        qs = qs.exclude(pk__in=leidas_ids)
    total = qs.count()
    desde = (pagina - 1) * limite
    datos = [{'id': a.pk, 'titulo': a.titulo, 'contenido': a.contenido,
              'categoria': a.categoria, 'visible_desde': a.visible_desde,
              'leida': a.pk in leidas_ids}
             for a in qs[desde:desde+limite]]
    return resultado({'total': total, 'no_leidas': avisos_visibles(request.user).exclude(
        pk__in=leidas_ids).count(), 'pagina': pagina, 'limite': limite, 'resultados': datos})


@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def notificacion_leer(request, pk):
    if not autorizado(request.user):
        return resultado({'detalle': 'No autorizado.'}, 403)
    aviso = get_object_or_404(avisos_visibles(request.user), pk=pk)
    LecturaAvisoVendedor.objects.get_or_create(vendedor=request.user, aviso=aviso)
    return resultado({'id': aviso.pk, 'leida': True})


@api_view(['GET', 'PATCH'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def perfil_datos(request):
    if not autorizado(request.user):
        return resultado({'detalle': 'No autorizado.'}, 403)
    u = request.user
    if request.method == 'PATCH':
        # El correo corporativo se cambia desde administracion tras verificar identidad.
        permitidos = {'first_name': 150, 'last_name': 150}
        if not isinstance(request.data, dict) or not set(request.data).issubset(permitidos):
            return resultado({'detalle': 'Solo se pueden editar nombre y apellido; el correo lo gestiona administracion.'}, 400)
        cambios = {}
        for key, val in request.data.items():
            if not isinstance(val, str) or len(val.strip()) > permitidos[key]:
                return resultado({'detalle': f'{key}: dato invalido.'}, 400)
            cambios[key] = val.strip()
        for key, val in cambios.items():
            setattr(u, key, val)
        if cambios:
            u.save(update_fields=list(cambios))
    return resultado({'id': u.pk, 'usuario': u.username, 'nombre': u.first_name,
                      'apellido': u.last_name, 'correo': u.email, 'activo': u.is_active,
                      'sede_id': sede_de(u)})


@api_view(['GET', 'PATCH'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def preferencias(request):
    if not autorizado(request.user):
        return resultado({'detalle': 'No autorizado.'}, 403)
    obj, _ = PreferenciasVendedor.objects.get_or_create(usuario=request.user)
    if request.method == 'PATCH':
        permitidos = {'avisos_internos', 'campanas', 'recordatorios'}
        if not isinstance(request.data, dict) or not set(request.data).issubset(permitidos):
            return resultado({'detalle': 'Preferencias invalidas.'}, 400)
        campos = []
        for key, val in request.data.items():
            if type(val) is not bool:
                return resultado({'detalle': 'Cada preferencia debe ser verdadero o falso.'}, 400)
            setattr(obj, key, val)
            campos.append(key)
        if campos:
            obj.save(update_fields=campos)
    return resultado({'avisos_internos': obj.avisos_internos,
                      'campanas': obj.campanas, 'recordatorios': obj.recordatorios})


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def serie_resultados(request):
    """Serie historica de cierres confirmados; NO interpreta cotizaciones como ventas."""
    if not autorizado(request.user):
        return resultado({'detalle': 'No autorizado.'}, 403)
    try:
        meses = int(request.query_params.get('meses', '12'))
    except (TypeError, ValueError):
        return resultado({'detalle': 'meses debe ser un numero.'}, 400)
    if not 1 <= meses <= 24:
        return resultado({'detalle': 'meses fuera de rango (1-24).'}, 400)
    vendedor_id = request.query_params.get('vendedor_id')
    if vendedor_id and not gerente(request.user):
        return resultado({'detalle': 'No puedes consultar otro vendedor.'}, 403)
    qs = OportunidadComercial.objects.filter(estado='ganada', confirmado_en__isnull=False)
    cot_qs = CotizacionApp.objects.filter(estado='emitida')
    if vendedor_id:
        if not vendedor_id.isdecimal():
            return resultado({'detalle': 'vendedor_id invalido.'}, 400)
        qs = qs.filter(vendedor_id=int(vendedor_id))
        cot_qs = cot_qs.filter(vendedor_id=int(vendedor_id))
    elif not gerente(request.user):
        qs = qs.filter(vendedor=request.user)
        cot_qs = cot_qs.filter(vendedor=request.user)
    today = timezone.localdate()
    registros = []
    for desplazamiento in reversed(range(meses)):
        n = today.year * 12 + today.month - 1 - desplazamiento
        year, mo = divmod(n, 12)
        year, mo = year, mo + 1
        cierres = qs.filter(confirmado_en__year=year, confirmado_en__month=mo).aggregate(
            cantidad=Count('id'), monto=Sum('monto_confirmado'))
        cots = cot_qs.filter(fecha_emision__year=year, fecha_emision__month=mo).aggregate(
            cantidad=Count('id'), monto=Sum('total'))
        registros.append({'mes': f'{year:04d}-{mo:02d}',
                          'cierres': cierres['cantidad'] or 0,
                          'monto_cierres_usd': str(cierres['monto'] or Decimal('0.00')),
                          'cotizaciones': cots['cantidad'] or 0,
                          'monto_cotizado_usd': str(cots['monto'] or Decimal('0.00'))})
    return resultado({'moneda': 'USD', 'meses': registros,
                      'nota': 'Cierres confirmados comercialmente; no equivalen a facturacion.'})
