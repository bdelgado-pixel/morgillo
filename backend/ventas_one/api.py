"""API privada comercial: la app nunca elige el propietario ni modifica cifras cerradas.
Las aprobaciones de descuentos NO alteran todavía el motor de cotizaciones.
"""
from datetime import date, datetime
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models import Count, Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from rest_framework.exceptions import ValidationError as DRFValidationError
from inventario.cotizaciones import CotizacionApp
from inventario.precios_zona import PrecioZonaApp
from .models import ClienteComercial, OportunidadComercial, ActividadComercial, MetaVendedor, SolicitudDescuento, AvisoComercial, RegistroAuditoriaComercial
from .serializers import ClienteSerializer, OportunidadSerializer, ActividadSerializer, MetaSerializer, DescuentoSerializer, AvisoSerializer
from .security import autorizado, gerente, sede_de, propietario_para, visibles


def ok(datos, status=200):
    r = Response(datos, status=status)
    r['Cache-Control'] = 'private, no-store'
    return r


def denied():
    return ok({'detalle': 'No autorizado.'}, 403)


def fail(s, status=400):
    return ok({'detalle': str(s)}, status)


def pagina(qs, request, serializer):
    p = PageNumberPagination()
    p.page_size = 30
    p.max_page_size = 30
    resultados = p.paginate_queryset(qs, request)
    return ok({'total': p.page.paginator.count, 'pagina': p.page.number,
               'paginas': p.page.paginator.num_pages,
               'resultados': serializer(resultados, many=True).data})


def auditar(actor, entidad, obj, accion, detalle=None):
    RegistroAuditoriaComercial.objects.create(actor=actor, entidad=entidad,
          objeto_id=obj.pk, accion=accion, detalle=detalle or {})


def validar_cliente_propietario(cliente, vendedor):
    if cliente.vendedor_id != vendedor.pk or cliente.archivado:
        raise DRFValidationError({'cliente': ['Cliente no disponible para este vendedor.']})


def validar_cotizacion(cotizacion_id, vendedor, cliente):
    if cotizacion_id in (None, ''):
        return None
    cot = get_object_or_404(CotizacionApp, pk=cotizacion_id, vendedor=vendedor, estado='emitida')
    if cliente.documento and cot.cliente_documento and cliente.documento.strip() != cot.cliente_documento.strip():
        raise DRFValidationError({'cotizacion_id': ['El documento del cliente no coincide con la proforma.']})
    return cot


@api_view(['GET', 'POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def clientes(request):
    if not autorizado(request.user):
        return denied()
    if request.method == 'GET':
        qs = visibles(ClienteComercial.objects.all(), request.user).filter(archivado=False)
        q = str(request.query_params.get('q', '')).strip()[:100]
        if q:
            qs = qs.filter(Q(nombre__icontains=q) | Q(documento__icontains=q))
        return pagina(qs.order_by('-pk'), request, ClienteSerializer)
    s = ClienteSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    try:
        propietario = propietario_para(request.user, request.data)
    except ValueError as ex:
        return fail(ex)
    try:
        with transaction.atomic():
            obj = s.save(vendedor=propietario, sede_id=sede_de(propietario))
            auditar(request.user, 'cliente', obj, 'crear')
    except IntegrityError:
        return fail('Ya existe un cliente con ese documento para ese vendedor.', 409)
    return ok(ClienteSerializer(obj).data, 201)


@api_view(['GET', 'PATCH'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def cliente_detalle(request, pk):
    if not autorizado(request.user):
        return denied()
    obj = get_object_or_404(visibles(ClienteComercial.objects.all(), request.user), pk=pk, archivado=False)
    if request.method == 'GET':
        return ok(ClienteSerializer(obj).data)
    s = ClienteSerializer(obj, data=request.data, partial=True)
    s.is_valid(raise_exception=True)
    try:
        with transaction.atomic():
            s.save()
            auditar(request.user, 'cliente', obj, 'editar')
    except IntegrityError:
        return fail('Documento duplicado para este vendedor.', 409)
    return ok(s.data)


@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def cliente_archivar(request, pk):
    if not autorizado(request.user):
        return denied()
    with transaction.atomic():
        obj = get_object_or_404(visibles(ClienteComercial.objects.select_for_update(), request.user), pk=pk, archivado=False)
        if obj.oportunidades.filter(estado__in=['abierta', 'cierre_solicitado']).exists():
            return fail('Cierra primero las oportunidades pendientes.', 409)
        obj.archivado = True
        obj.save(update_fields=['archivado', 'actualizado_en'])
        auditar(request.user, 'cliente', obj, 'archivar')
    return ok({'id': obj.pk, 'archivado': True})


@api_view(['GET', 'POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def oportunidades(request):
    if not autorizado(request.user):
        return denied()
    if request.method == 'GET':
        qs = visibles(OportunidadComercial.objects.all(), request.user)
        etapa = request.query_params.get('etapa')
        if etapa:
            qs = qs.filter(etapa=etapa)
        return pagina(qs.order_by('-pk'), request, OportunidadSerializer)
    s = OportunidadSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    try:
        propietario = propietario_para(request.user, request.data)
    except ValueError as ex:
        return fail(ex)
    cliente = s.validated_data['cliente']
    validar_cliente_propietario(cliente, propietario)
    cot = validar_cotizacion(s.validated_data.pop('cotizacion_id', None), propietario, cliente)
    try:
        with transaction.atomic():
            obj = s.save(vendedor=propietario, cotizacion=cot)
            auditar(request.user, 'oportunidad', obj, 'crear')
    except IntegrityError:
        return fail('La proforma ya está vinculada a otra oportunidad.', 409)
    return ok(OportunidadSerializer(obj).data, 201)


@api_view(['GET', 'PATCH'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def oportunidad_detalle(request, pk):
    if not autorizado(request.user):
        return denied()
    obj = get_object_or_404(visibles(OportunidadComercial.objects.all(), request.user), pk=pk)
    if request.method == 'GET':
        return ok(OportunidadSerializer(obj).data)
    if obj.estado != 'abierta':
        return fail('La oportunidad ya no admite cambios.', 409)
    s = OportunidadSerializer(obj, data=request.data, partial=True)
    s.is_valid(raise_exception=True)
    cliente = s.validated_data.get('cliente', obj.cliente)
    validar_cliente_propietario(cliente, obj.vendedor)
    nuevo_cot = s.validated_data.pop('cotizacion_id', 'SIN_CAMBIO')
    if nuevo_cot == 'SIN_CAMBIO':
        nuevo_cot = obj.cotizacion
    else:
        nuevo_cot = validar_cotizacion(nuevo_cot, obj.vendedor, cliente)
    try:
        with transaction.atomic():
            obj = s.save(cotizacion=nuevo_cot)
            auditar(request.user, 'oportunidad', obj, 'editar')
    except IntegrityError:
        return fail('La proforma ya está vinculada a otra oportunidad.', 409)
    return ok(OportunidadSerializer(obj).data)


@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def oportunidad_estado(request, pk, accion):
    if not autorizado(request.user):
        return denied()
    if accion not in ('solicitar-cierre', 'confirmar-cierre', 'rechazar-cierre', 'perder'):
        raise Http404
    if accion in ('confirmar-cierre', 'rechazar-cierre') and not gerente(request.user):
        return denied()
    with transaction.atomic():
        obj = get_object_or_404(visibles(OportunidadComercial.objects.select_for_update().select_related('cotizacion'), request.user), pk=pk)
        if accion in ('solicitar-cierre', 'perder'):
            if obj.estado != 'abierta':
                return fail('La oportunidad no está abierta.', 409)
            if accion == 'solicitar-cierre':
                if not obj.cotizacion_id or obj.cotizacion.estado != 'emitida':
                    return fail('Vincula una proforma emitida antes de solicitar el cierre.', 409)
                obj.estado = 'cierre_solicitado'
            else:
                obj.estado = 'perdida'
        else:
            if obj.estado != 'cierre_solicitado':
                return fail('No existe una solicitud de cierre pendiente.', 409)
            if accion == 'confirmar-cierre':
                if not obj.cotizacion or obj.cotizacion.estado != 'emitida':
                    return fail('La proforma no está vigente.', 409)
                obj.monto_confirmado = obj.cotizacion.total
                obj.confirmado_en = timezone.now()
                obj.confirmado_por = request.user
                obj.estado = 'ganada'
            else:
                obj.estado = 'abierta'
        obj.save()
        auditar(request.user, 'oportunidad', obj, accion)
    return ok(OportunidadSerializer(obj).data)


@api_view(['GET', 'POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def agenda(request):
    if not autorizado(request.user):
        return denied()
    if request.method == 'GET':
        qs = visibles(ActividadComercial.objects.all(), request.user)
        pendientes = request.query_params.get('pendientes')
        if pendientes == '1':
            qs = qs.filter(completada_en__isnull=True)
        return pagina(qs.order_by('programada_para', 'pk'), request, ActividadSerializer)
    s = ActividadSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    try:
        propietario = propietario_para(request.user, request.data)
    except ValueError as ex:
        return fail(ex)
    c = s.validated_data['cliente']
    validar_cliente_propietario(c, propietario)
    opp = s.validated_data.get('oportunidad')
    if opp and (opp.vendedor_id != propietario.pk or opp.cliente_id != c.pk):
        return fail('La oportunidad no pertenece al cliente indicado.')
    with transaction.atomic():
        obj = s.save(vendedor=propietario)
        auditar(request.user, 'agenda', obj, 'crear')
    return ok(ActividadSerializer(obj).data, 201)


@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def agenda_completar(request, pk):
    if not autorizado(request.user):
        return denied()
    with transaction.atomic():
        obj = get_object_or_404(visibles(ActividadComercial.objects.select_for_update(), request.user), pk=pk)
        if obj.completada_en is None:
            obj.completada_en = timezone.now()
            obj.save(update_fields=['completada_en'])
            auditar(request.user, 'agenda', obj, 'completar')
    return ok(ActividadSerializer(obj).data)


def mes_de(v):
    try:
        d = date.fromisoformat(str(v) + '-01')
    except (TypeError, ValueError):
        raise DRFValidationError({'mes': ['Usa YYYY-MM.']})
    return d


@api_view(['GET', 'POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def metas(request):
    if not autorizado(request.user):
        return denied()
    if request.method == 'GET':
        qs = visibles(MetaVendedor.objects.all(), request.user)
        if request.query_params.get('mes'):
            qs = qs.filter(mes=mes_de(request.query_params['mes']))
        return pagina(qs.order_by('-mes', '-pk'), request, MetaSerializer)
    if not gerente(request.user):
        return denied()
    vendedor_pk = request.data.get('vendedor_id')
    u = get_object_or_404(get_user_model().objects.filter(is_active=True, groups__name='Vendedor'), pk=vendedor_pk)
    mes = mes_de(request.data.get('mes'))
    try:
        valor = Decimal(str(request.data.get('objetivo_usd')))
    except Exception:
        return fail('objetivo_usd inválido.')
    if not valor.is_finite() or not (Decimal('0') < valor <= Decimal('999999999999.99')) or valor.as_tuple().exponent < -2:
        return fail('objetivo_usd debe ser positivo y tener máximo dos decimales.')
    with transaction.atomic():
        obj, created = MetaVendedor.objects.update_or_create(vendedor=u, mes=mes,
            defaults={'objetivo_usd': valor, 'asignado_por': request.user})
        auditar(request.user, 'meta', obj, 'crear' if created else 'actualizar', {'objetivo_usd': str(valor)})
    return ok(MetaSerializer(obj).data, 201 if created else 200)


@api_view(['GET', 'POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def descuentos(request):
    if not autorizado(request.user):
        return denied()
    if request.method == 'GET':
        qs = visibles(SolicitudDescuento.objects.all(), request.user)
        return pagina(qs.order_by('-pk'), request, DescuentoSerializer)
    s = DescuentoSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    try:
        propietario = propietario_para(request.user, request.data)
    except ValueError as ex:
        return fail(ex)
    validar_cliente_propietario(s.validated_data['cliente'], propietario)
    p = s.validated_data['producto']
    zona = s.validated_data['zona']
    ver = s.validated_data['version_precio']
    if not PrecioZonaApp.objects.filter(producto=p, zona=zona, revisado=True, version=ver, monto__gt=0).exists():
        return fail('El precio ya no está aprobado o la versión cambió.', 409)
    with transaction.atomic():
        obj = s.save(vendedor=propietario)
        auditar(request.user, 'descuento', obj, 'solicitar')
    res = dict(DescuentoSerializer(obj).data)
    res['aplicable_a_emision'] = False
    return ok(res, 201)


@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def resolver_descuento(request, pk):
    if not gerente(request.user):
        return denied()
    decision = request.data.get('decision')
    if decision not in ('aprobado', 'rechazado'):
        return fail('decision debe ser aprobado o rechazado.')
    comentario = str(request.data.get('comentario', '')).strip()
    if not comentario or len(comentario) > 500:
        return fail('Indica un comentario de resolución (máximo 500 caracteres).')
    with transaction.atomic():
        obj = get_object_or_404(SolicitudDescuento.objects.select_for_update(), pk=pk)
        if obj.estado != 'pendiente':
            return fail('La solicitud ya fue resuelta.', 409)
        if obj.vendedor_id == request.user.pk:
            return fail('No puedes aprobar tu propia solicitud.', 403)
        if decision == 'aprobado' and not PrecioZonaApp.objects.filter(producto_id=obj.producto_id,
                zona=obj.zona, version=obj.version_precio, revisado=True).exists():
            return fail('El precio fue modificado; soliciten un descuento nuevo.', 409)
        obj.estado = decision
        obj.resuelto_por = request.user
        obj.resuelto_en = timezone.now()
        obj.comentario_resolucion = comentario
        obj.save()
        auditar(request.user, 'descuento', obj, 'resolver', {'decision': decision})
    res = dict(DescuentoSerializer(obj).data)
    res['aplicable_a_emision'] = bool(obj.estado == 'aprobado' and obj.cotizacion_aplicada_id is None)
    return ok(res)


@api_view(['GET', 'POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def avisos(request):
    if not autorizado(request.user):
        return denied()
    if request.method == 'GET':
        qs = AvisoComercial.objects.all()
        if not gerente(request.user):
            ahora = timezone.now()
            sede_id = sede_de(request.user)
            qs = qs.filter(publicado=True, visible_desde__lte=ahora).filter(
                Q(visible_hasta__isnull=True) | Q(visible_hasta__gte=ahora))
            if sede_id:
                qs = qs.filter(Q(sede__isnull=True) | Q(sede_id=sede_id))
            else:
                qs = qs.filter(sede__isnull=True)
        return pagina(qs.order_by('-visible_desde', '-pk'), request, AvisoSerializer)
    if not gerente(request.user):
        return denied()
    s = AvisoSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    desde = s.validated_data.get('visible_desde', timezone.now())
    hasta = s.validated_data.get('visible_hasta')
    if hasta and hasta <= desde:
        return fail('visible_hasta debe ser posterior a visible_desde.')
    with transaction.atomic():
        obj = s.save(creado_por=request.user)
        auditar(request.user, 'aviso', obj, 'crear')
    return ok(AvisoSerializer(obj).data, 201)


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def resultados(request):
    if not autorizado(request.user):
        return denied()
    mes = mes_de(request.query_params.get('mes', timezone.localdate().strftime('%Y-%m')))
    filtro = Q(confirmado_en__year=mes.year, confirmado_en__month=mes.month, estado='ganada')
    qs = visibles(OportunidadComercial.objects.filter(filtro), request.user)
    dato = qs.aggregate(cierres=Count('id'), monto=Sum('monto_confirmado'))
    por_marca = list(qs.values('marca').annotate(cierres=Count('id'), monto=Sum('monto_confirmado')).order_by('-monto')[:15])
    cotizaciones = visibles(CotizacionApp.objects.filter(fecha_emision__year=mes.year,
                   fecha_emision__month=mes.month, estado='emitida'), request.user)
    resumen_cots = cotizaciones.aggregate(cantidad=Count('id'), monto=Sum('total'))
    oportunidades_activas = visibles(OportunidadComercial.objects.filter(estado__in=['abierta','cierre_solicitado']), request.user).count()
    if gerente(request.user) and request.query_params.get('vendedor_id'):
        # Para administradores, mostrar todos por defecto. El filtro por vendedor se usa en un endpoint posterior.
        return fail('Filtro vendedor_id todavía no soportado: consulta vista general.', 400)
    meta = None
    if not gerente(request.user):
        meta = MetaVendedor.objects.filter(vendedor=request.user, mes=mes).first()
    objetivo = meta.objetivo_usd if meta else None
    monto = dato['monto'] or Decimal('0.00')
    return ok({
        'mes': mes.strftime('%Y-%m'),
        'cotizaciones_mes': resumen_cots['cantidad'] or 0,
        'monto_cotizado_usd': str(resumen_cots['monto'] or Decimal('0.00')),
        'oportunidades_activas': oportunidades_activas,
        'cierres_confirmados': dato['cierres'] or 0,
        'monto_cierres_confirmados_usd': str(monto),
        'meta_usd': str(objetivo) if objetivo is not None else None,
        'avance_meta_pct': str((monto * 100 / objetivo).quantize(Decimal('0.01'))) if objetivo else None,
        'cierres_por_marca': [
            {'marca': x['marca'] or 'Sin marca', 'cierres': x['cierres'], 'monto_usd': str(x['monto'] or 0)}
            for x in por_marca
        ],
        'nota': 'Cierres confirmados comercialmente, no facturación tributaria. Cotizaciones no son ventas.'
    })
