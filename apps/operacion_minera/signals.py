"""
Signals del módulo Operación Minera
"""
from django.db.models.signals import post_save, pre_save, post_delete
from django.dispatch import receiver
from apps.operacion_minera.models import (
    Cuadrilla,
    HistorialIntegrantesCuadrilla,
    HistorialTurnoCuadrilla,
    CalendarioCuadrilla,
    OperacionDiaria,
    FrenteTrabajo,
    Veta,
)


@receiver(post_save, sender=HistorialTurnoCuadrilla)
def actualizar_turno_cuadrilla(sender, instance, created, **kwargs):
    """
    Cuando se registra un cambio de turno, actualizar
    el turno_actual de la cuadrilla.
    """
    if created:
        cuadrilla = instance.cuadrilla
        cuadrilla.turno_actual = instance.turno_nuevo
        cuadrilla.save(update_fields=['turno_actual', 'ultima_actualizacion'])


@receiver(pre_save, sender=CalendarioCuadrilla)
def validar_composicion_cuadrilla(sender, instance, **kwargs):
    """
    Antes de asignar una cuadrilla a un frente, verificar
    que tenga la composición completa (1 perforista, 1 ayudante, 2 peones).

    Solo aplica para estado TRABAJANDO.
    """
    from django.core.exceptions import ValidationError

    if instance.estado == 'TRABAJANDO':
        if not instance.cuadrilla.esta_completa:
            composicion = instance.cuadrilla.composicion_actual

            faltantes = []
            if not composicion['perforista']:
                faltantes.append('Perforista')
            if not composicion['ayudante']:
                faltantes.append('Ayudante')
            if len(composicion['peones']) < 2:
                faltantes.append(f'{2 - len(composicion["peones"])} Peon(es)')

            raise ValidationError(
                f'La cuadrilla {instance.cuadrilla.codigo} no tiene composición completa. '
                f'Faltan: {", ".join(faltantes)}'
            )


@receiver(post_save, sender=HistorialIntegrantesCuadrilla)
def verificar_estado_cuadrilla(sender, instance, created, **kwargs):
    """
    Después de agregar/quitar integrantes, verificar si la cuadrilla
    debe pasar a inactiva por falta de personal.

    Si no tiene al menos 1 integrante activo, marcarla como inactiva.
    """
    cuadrilla = instance.cuadrilla

    # Contar integrantes activos
    integrantes_activos = cuadrilla.historial_integrantes.filter(
        fecha_fin__isnull=True
    ).count()

    # Si no hay integrantes y está activa, desactivarla
    if integrantes_activos == 0 and cuadrilla.activa:
        from django.utils import timezone
        cuadrilla.activa = False
        if not cuadrilla.fecha_disolucion:
            cuadrilla.fecha_disolucion = timezone.now().date()
        if not cuadrilla.motivo_disolucion:
            cuadrilla.motivo_disolucion = 'Sin integrantes activos'
        cuadrilla.save(update_fields=[
            'activa',
            'fecha_disolucion',
            'motivo_disolucion',
            'ultima_actualizacion'
        ])


# ==========================================
# SIGNALS PARA OPERACION DIARIA
# ==========================================

@receiver(post_save, sender=OperacionDiaria)
def actualizar_avance_frente(sender, instance, created, **kwargs):
    """
    Cuando se registra una operación, actualizar el avance
    del frente de trabajo.
    """
    frente = instance.frente_trabajo

    # Sumar avance lineal
    if instance.avance_metros_lineales > 0:
        frente.avance_metros_lineales += instance.avance_metros_lineales

    # Sumar avance vertical
    if instance.avance_metros_verticales > 0:
        frente.avance_vertical_metros += instance.avance_metros_verticales

    frente.save(update_fields=[
        'avance_metros_lineales',
        'avance_vertical_metros',
        'nivel_actual_msnm',
        'ultima_actualizacion'
    ])


@receiver(post_delete, sender=OperacionDiaria)
def restar_avance_frente(sender, instance, **kwargs):
    """
    Cuando se elimina una operación, restar el avance del frente.
    """
    frente = instance.frente_trabajo

    # Restar avance lineal
    if instance.avance_metros_lineales > 0:
        frente.avance_metros_lineales -= instance.avance_metros_lineales
        if frente.avance_metros_lineales < 0:
            frente.avance_metros_lineales = 0

    # Restar avance vertical
    if instance.avance_metros_verticales > 0:
        frente.avance_vertical_metros -= instance.avance_metros_verticales
        if frente.avance_vertical_metros < 0:
            frente.avance_vertical_metros = 0

    frente.save(update_fields=[
        'avance_metros_lineales',
        'avance_vertical_metros',
        'nivel_actual_msnm',
        'ultima_actualizacion'
    ])


@receiver(post_save, sender=OperacionDiaria)
def actualizar_potencia_veta(sender, instance, created, **kwargs):
    """
    Cuando se registra una operación con potencia de veta,
    recalcular la potencia promedio de la veta.
    """
    if instance.veta and instance.potencia_veta_metros:
        # Recalcular potencia promedio de la veta
        instance.veta.calcular_potencia_promedio()


@receiver(post_save, sender=OperacionDiaria)
def crear_calendario_cuadrilla(sender, instance, created, **kwargs):
    """
    Cuando se registra una operación, asegurarse de que exista
    un registro en CalendarioCuadrilla para esa fecha/turno.
    """
    if created:
        # Verificar si ya existe un calendario para esa fecha/turno
        from apps.operacion_minera.models import CalendarioCuadrilla

        calendario, created_cal = CalendarioCuadrilla.objects.get_or_create(
            cuadrilla=instance.cuadrilla,
            fecha=instance.fecha,
            turno=instance.turno,
            defaults={
                'frente_trabajo': instance.frente_trabajo,
                'estado': 'TRABAJANDO',
                'observaciones': 'Creado automáticamente desde OperacionDiaria'
            }
        )
