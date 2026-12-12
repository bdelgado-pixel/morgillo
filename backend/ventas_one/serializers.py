from rest_framework import serializers
from .models import ClienteComercial, OportunidadComercial, ActividadComercial, MetaVendedor, SolicitudDescuento, AvisoComercial


class ClienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClienteComercial
        fields = ['id','vendedor','sede','nombre','documento','telefono','correo','direccion','observaciones','archivado','creado_en','actualizado_en']
        read_only_fields = ['id','vendedor','sede','archivado','creado_en','actualizado_en']


class OportunidadSerializer(serializers.ModelSerializer):
    cotizacion_id = serializers.IntegerField(required=False, allow_null=True, write_only=True)
    class Meta:
        model = OportunidadComercial
        fields = ['id','vendedor','cliente','titulo','marca','etapa','estado','cotizacion','cotizacion_id','monto_confirmado','confirmado_por','confirmado_en','fecha_estimada','notas','creado_en','actualizado_en']
        read_only_fields = ['id','vendedor','estado','cotizacion','monto_confirmado','confirmado_por','confirmado_en','creado_en','actualizado_en']


class ActividadSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActividadComercial
        fields = ['id','vendedor','cliente','oportunidad','tipo','descripcion','programada_para','completada_en','creado_en']
        read_only_fields = ['id','vendedor','completada_en','creado_en']


class MetaSerializer(serializers.ModelSerializer):
    mes = serializers.DateField(format='%Y-%m-%d')
    class Meta:
        model = MetaVendedor
        fields = ['id','vendedor','mes','objetivo_usd','asignado_por','actualizado_en']
        read_only_fields = ['id','asignado_por','actualizado_en']


class DescuentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = SolicitudDescuento
        fields = ['id','vendedor','cliente','producto','zona','version_precio','porcentaje','cantidad_autorizada','motivo','cotizacion_aplicada','estado','resuelto_por','resuelto_en','comentario_resolucion','creado_en']
        read_only_fields = ['id','vendedor','cotizacion_aplicada','estado','resuelto_por','resuelto_en','comentario_resolucion','creado_en']


class AvisoSerializer(serializers.ModelSerializer):
    class Meta:
        model = AvisoComercial
        fields = ['id','titulo','contenido','categoria','sede','publicado','visible_desde','visible_hasta','creado_en']
        read_only_fields = ['id','creado_en']
