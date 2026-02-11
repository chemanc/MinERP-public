"""
Signals para el sistema de alertas automáticas

FASE 9: Detecta automáticamente condiciones que requieren atención y genera alertas
"""
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone
from datetime import timedelta
from apps.operacion_minera.models import (
    Cuadrilla,
    HistorialIntegrantesCuadrilla,
    FrenteTrabajo,
    SupervisorFrenteTrabajo,
    OperacionDiaria,
    Alerta,
    HistorialTurnoCuadrilla,
)
from apps.operacion_minera.choices import (
    TipoAlerta,
    PrioridadAlerta,
    EstadoAlerta,
)


@receiver(post_save, sender=HistorialIntegrantesCuadrilla)
def verificar_composicion_cuadrilla(sender, instance, created, **kwargs):
    """
    Verifica si una cuadrilla está incompleta al cambiar su composición.
    Genera alerta ALTA si no tiene 4 integrantes activos.
    """
    cuadrilla = instance.cuadrilla

    # Solo verificar cuadrillas activas
    if not cuadrilla.activa:
        return

    # Si la cuadrilla ahora está completa, auto-descartar alertas previas
    if cuadrilla.composicion_completa:
        Alerta.objects.filter(
            cuadrilla=cuadrilla,
            tipo=TipoAlerta.CUADRILLA_INCOMPLETA,
            estado__in=[EstadoAlerta.PENDIENTE, EstadoAlerta.EN_REVISION]
        ).update(
            estado=EstadoAlerta.DESCARTADA,
            auto_descartada=True,
            fecha_resolucion=timezone.now(),
            notas_resolucion="Cuadrilla completada automáticamente"
        )
        return

    # Si está incompleta, verificar si ya existe alerta activa
    alerta_existente = Alerta.objects.filter(
        cuadrilla=cuadrilla,
        tipo=TipoAlerta.CUADRILLA_INCOMPLETA,
        estado__in=[EstadoAlerta.PENDIENTE, EstadoAlerta.EN_REVISION]
    ).exists()

    if not alerta_existente:
        # Crear nueva alerta
        composicion = cuadrilla.composicion_actual
        integrantes_actuales = sum(1 for v in composicion.values() if v is not None)

        Alerta.objects.create(
            titulo=f"Cuadrilla {cuadrilla.codigo} está incompleta",
            descripcion=(
                f"La cuadrilla {cuadrilla.codigo} - {cuadrilla.nombre} "
                f"tiene solo {integrantes_actuales} de 4 integrantes requeridos.\n\n"
                f"Composición actual:\n"
                f"- Perforista: {'✓' if composicion.get('perforista') else '✗ FALTA'}\n"
                f"- Ayudante: {'✓' if composicion.get('ayudante') else '✗ FALTA'}\n"
                f"- Peón 1: {'✓' if composicion.get('peon_1') else '✗ FALTA'}\n"
                f"- Peón 2: {'✓' if composicion.get('peon_2') else '✗ FALTA'}"
            ),
            tipo=TipoAlerta.CUADRILLA_INCOMPLETA,
            prioridad=PrioridadAlerta.ALTA,
            cuadrilla=cuadrilla
        )


@receiver(post_save, sender=SupervisorFrenteTrabajo)
def verificar_supervisor_frente(sender, instance, created, **kwargs):
    """
    Verifica si un frente activo tiene supervisor asignado.
    Genera alerta MEDIA si un frente ACTIVO no tiene supervisor actual.
    """
    frente = instance.frente_trabajo

    # Solo verificar frentes activos
    if frente.estado != 'ACTIVO':
        return

    # Si ahora tiene supervisor, auto-descartar alertas previas
    supervisor_actual = SupervisorFrenteTrabajo.objects.filter(
        frente_trabajo=frente,
        fecha_fin__isnull=True
    ).exists()

    if supervisor_actual:
        Alerta.objects.filter(
            frente_trabajo=frente,
            tipo=TipoAlerta.FRENTE_SIN_SUPERVISOR,
            estado__in=[EstadoAlerta.PENDIENTE, EstadoAlerta.EN_REVISION]
        ).update(
            estado=EstadoAlerta.DESCARTADA,
            auto_descartada=True,
            fecha_resolucion=timezone.now(),
            notas_resolucion="Supervisor asignado automáticamente"
        )
        return

    # Si no tiene supervisor, verificar si ya existe alerta
    alerta_existente = Alerta.objects.filter(
        frente_trabajo=frente,
        tipo=TipoAlerta.FRENTE_SIN_SUPERVISOR,
        estado__in=[EstadoAlerta.PENDIENTE, EstadoAlerta.EN_REVISION]
    ).exists()

    if not alerta_existente:
        Alerta.objects.create(
            titulo=f"Frente {frente.codigo} sin supervisor",
            descripcion=(
                f"El frente de trabajo {frente.codigo} - {frente.nombre} "
                f"está ACTIVO pero no tiene un supervisor asignado actualmente.\n\n"
                f"Labor: {frente.labor.nombre}\n"
                f"Tipo: {frente.get_tipo_frente_display()}\n"
                f"Veta: {frente.veta.nombre if frente.veta else 'N/A'}"
            ),
            tipo=TipoAlerta.FRENTE_SIN_SUPERVISOR,
            prioridad=PrioridadAlerta.MEDIA,
            frente_trabajo=frente
        )


@receiver(post_save, sender=HistorialTurnoCuadrilla)
def verificar_rotacion_turno(sender, instance, created, **kwargs):
    """
    Verifica si una cuadrilla necesita rotar de turno (más de 10 días).
    Genera alerta MEDIA si han pasado más de 10 días en el mismo turno.
    """
    cuadrilla = instance.cuadrilla

    if not cuadrilla.activa:
        return

    dias_en_turno = cuadrilla.dias_en_turno_actual

    # Si rotó recientemente, auto-descartar alertas previas
    if dias_en_turno <= 10:
        Alerta.objects.filter(
            cuadrilla=cuadrilla,
            tipo=TipoAlerta.ROTACION_TURNO_PENDIENTE,
            estado__in=[EstadoAlerta.PENDIENTE, EstadoAlerta.EN_REVISION]
        ).update(
            estado=EstadoAlerta.DESCARTADA,
            auto_descartada=True,
            fecha_resolucion=timezone.now(),
            notas_resolucion="Turno rotado automáticamente"
        )
        return

    # Si lleva más de 10 días, generar alerta
    alerta_existente = Alerta.objects.filter(
        cuadrilla=cuadrilla,
        tipo=TipoAlerta.ROTACION_TURNO_PENDIENTE,
        estado__in=[EstadoAlerta.PENDIENTE, EstadoAlerta.EN_REVISION]
    ).exists()

    if not alerta_existente and dias_en_turno > 10:
        prioridad = PrioridadAlerta.ALTA if dias_en_turno > 15 else PrioridadAlerta.MEDIA

        Alerta.objects.create(
            titulo=f"Cuadrilla {cuadrilla.codigo} debe rotar de turno",
            descripcion=(
                f"La cuadrilla {cuadrilla.codigo} - {cuadrilla.nombre} "
                f"lleva {dias_en_turno} días en turno {cuadrilla.get_turno_actual_display()}.\n\n"
                f"Se recomienda rotar turnos cada 10 días."
            ),
            tipo=TipoAlerta.ROTACION_TURNO_PENDIENTE,
            prioridad=prioridad,
            cuadrilla=cuadrilla
        )


@receiver(post_save, sender=OperacionDiaria)
def verificar_incidentes_operacion(sender, instance, created, **kwargs):
    """
    Genera alerta ALTA si una operación reporta incidentes.
    """
    if instance.hubo_incidentes and created:
        # Solo crear alerta si hay incidentes y es una operación nueva

        Alerta.objects.create(
            titulo=f"Incidente reportado - {instance.cuadrilla.codigo} / {instance.frente_trabajo.codigo}",
            descripcion=(
                f"Se reportó un incidente en la operación del día {instance.fecha}.\n\n"
                f"Cuadrilla: {instance.cuadrilla.codigo} - {instance.cuadrilla.nombre}\n"
                f"Frente: {instance.frente_trabajo.codigo} - {instance.frente_trabajo.nombre}\n"
                f"Turno: {instance.get_turno_display()}\n\n"
                f"Descripción del incidente:\n{instance.descripcion_incidentes}"
            ),
            tipo=TipoAlerta.INCIDENTE_REPORTADO,
            prioridad=PrioridadAlerta.ALTA,
            cuadrilla=instance.cuadrilla,
            frente_trabajo=instance.frente_trabajo,
            operacion=instance
        )


def verificar_operaciones_sin_registrar():
    """
    Función auxiliar para verificar si hay días sin operaciones registradas.
    Debe ejecutarse mediante un cron job diario o al inicio del día.
    """
    from datetime import date

    ayer = date.today() - timedelta(days=1)

    # Obtener cuadrillas activas
    cuadrillas_activas = Cuadrilla.objects.filter(activa=True)

    for cuadrilla in cuadrillas_activas:
        # Verificar si tiene operación registrada ayer
        tiene_operacion = OperacionDiaria.objects.filter(
            cuadrilla=cuadrilla,
            fecha=ayer
        ).exists()

        if not tiene_operacion:
            # Verificar si ya existe alerta para esta fecha
            alerta_existente = Alerta.objects.filter(
                cuadrilla=cuadrilla,
                tipo=TipoAlerta.OPERACION_SIN_REGISTRAR,
                fecha_generacion__date=date.today()
            ).exists()

            if not alerta_existente:
                Alerta.objects.create(
                    titulo=f"Cuadrilla {cuadrilla.codigo} sin operación registrada - {ayer}",
                    descripcion=(
                        f"La cuadrilla {cuadrilla.codigo} - {cuadrilla.nombre} "
                        f"no tiene operación registrada para el día {ayer}.\n\n"
                        f"Por favor verificar si:\n"
                        f"- La cuadrilla no trabajó ese día\n"
                        f"- Se olvidó registrar la operación\n"
                        f"- Hubo algún evento laboral"
                    ),
                    tipo=TipoAlerta.OPERACION_SIN_REGISTRAR,
                    prioridad=PrioridadAlerta.MEDIA,
                    cuadrilla=cuadrilla
                )
