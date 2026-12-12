from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import UnidadMaquinaria
from .reservas import ReservaMaquinaria, EventoReserva


def cerrar_reserva(reserva_id, destino, usuario=None):
    if destino not in ("vendida", "cancelada", "vencida"):
        raise ValidationError("Operacion no permitida.")

    with transaction.atomic():
        reserva = ReservaMaquinaria.objects.select_for_update().get(
            pk=reserva_id
        )
        if reserva.estado != "activa":
            return False

        ahora = timezone.now()

        if destino == "vencida" and reserva.fecha_vencimiento > ahora:
            return False

        if destino != "vencida" and reserva.fecha_vencimiento <= ahora:
            raise ValidationError(
                "La reserva vencio. Procesa primero su vencimiento."
            )

        estado_unidad = (
            "vendida" if destino == "vendida" else "disponible"
        )

        actualizado = UnidadMaquinaria.objects.filter(
            pk=reserva.unidad_id,
            estado="reservada",
        ).update(estado=estado_unidad)

        if actualizado != 1:
            raise ValidationError(
                "El estado de la maquinaria no coincide con la reserva."
            )

        ReservaMaquinaria.objects.filter(
            pk=reserva.pk, estado="activa"
        ).update(
            estado=destino, fecha_cierre=ahora
        )

        EventoReserva.objects.create(
            reserva=reserva,
            tipo=destino,
            usuario=usuario,
            detalle=(
                "Venta confirmada." if destino == "vendida"
                else "Reserva liberada automaticamente."
                if destino == "vencida"
                else "Reserva cancelada y unidad liberada."
            ),
        )


        # Auditoria dentro de la misma transaccion.
        from .auditoria import AuditoriaEvento
        from .servicio_auditoria import registrar_evento

        sede_nombre = reserva.unidad.sede.name

        anterior_auditoria = {
            "estado_reserva": "activa",
            "estado_unidad": "reservada",
            "unidad_id": reserva.unidad_id,
        }

        nuevo_auditoria = {
            "estado_reserva": destino,
            "estado_unidad": estado_unidad,
            "unidad_id": reserva.unidad_id,
            "fecha_cierre": ahora.isoformat(),
        }

        motivos = {
            "vendida": "Venta confirmada",
            "cancelada": "Reserva cancelada",
            "vencida": "Vencimiento automatico",
        }
        motivo = motivos[destino]

        if usuario is None:
            if destino != "vencida":
                raise ValidationError(
                    "Se requiere un usuario para cerrar la reserva."
                )

            AuditoriaEvento.objects.create(
                actor=None,
                actor_usuario="SISTEMA",
                accion="RESERVA",
                entidad="ReservaMaquinaria",
                objeto_id=str(reserva.pk),
                sede=sede_nombre,
                valor_anterior=anterior_auditoria,
                valor_nuevo=nuevo_auditoria,
                motivo=motivo,
            )
        else:
            registrar_evento(
                usuario=usuario,
                accion="RESERVA",
                entidad="ReservaMaquinaria",
                objeto_id=reserva.pk,
                anterior=anterior_auditoria,
                nuevo=nuevo_auditoria,
                motivo=motivo,
                sede=sede_nombre,
            )


        return True