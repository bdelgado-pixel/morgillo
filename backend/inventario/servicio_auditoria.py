from django.db import transaction
from .auditoria import AuditoriaEvento


def registrar_evento(
    *,
    usuario,
    accion,
    entidad,
    objeto_id,
    anterior,
    nuevo,
    motivo,
    sede="",
):
    if not usuario or not usuario.is_authenticated:
        raise ValueError("La operacion requiere un usuario autenticado.")

    if not motivo or not motivo.strip():
        raise ValueError("Es obligatorio indicar el motivo.")

    if not transaction.get_connection().in_atomic_block:
        raise RuntimeError(
            "La modificacion y la auditoria deben usar transaction.atomic()."
        )

    if not isinstance(anterior, dict) or not isinstance(nuevo, dict):
        raise ValueError("Los valores de auditoria deben ser diccionarios.")

    return AuditoriaEvento.objects.create(
        actor=usuario,
        actor_usuario=usuario.get_username(),
        accion=accion,
        entidad=entidad,
        objeto_id=str(objeto_id),
        valor_anterior=anterior,
        valor_nuevo=nuevo,
        motivo=motivo.strip(),
        sede=sede,
    )