"""
Signals automáticos para el módulo Personal de MinERP

Este módulo implementa signals que garantizan la integridad de datos
y automatizan procesos críticos como creación de registros y validaciones.
"""

from django.db.models.signals import post_save, pre_save, post_delete
from django.dispatch import receiver
from django.core.exceptions import ValidationError
from django.db import models
from .models import (
    PeriodoPagado, EventoLaboral, Trabajador, CuentaBancaria,
    RegistroTrabajo, Cargo, Pago
)


@receiver(post_save, sender=PeriodoPagado)
def verificar_registro_trabajo(sender, instance, created, **kwargs):
    """
    Signal: Verificar que el RegistroTrabajo exista cuando se crea PeriodoPagado.

    IMPORTANTE: Este signal NO intenta crear el RegistroTrabajo (eso lo hace
    PeriodoPagado.save()). Solo verifica que exista como medida de seguridad.
    """
    if created:
        # Verificar que el RegistroTrabajo se haya creado correctamente
        try:
            registro = instance.registro_trabajo
            # Si existe, todo está bien
        except RegistroTrabajo.DoesNotExist:
            # Si no existe, algo falló en PeriodoPagado.save()
            # Crear como backup de emergencia
            from datetime import timedelta

            fecha_inicio_descanso = instance.fecha_fin_trabajo + timedelta(days=1)
            fecha_fin_descanso = fecha_inicio_descanso + timedelta(days=instance.dias_descanso - 1)
            fecha_retorno = fecha_fin_descanso + timedelta(days=1)

            RegistroTrabajo.objects.create(
                empresa=instance.empresa,
                trabajador=instance.trabajador,
                regimen=instance.trabajador.regimen_actual,
                periodo_pagado=instance,
                fecha_subida=instance.fecha_inicio_trabajo,
                fecha_bajada=instance.fecha_fin_trabajo,
                fecha_inicio_descanso=fecha_inicio_descanso,
                fecha_fin_descanso=fecha_fin_descanso,
                fecha_retorno=fecha_retorno,
                dias_trabajados_efectivos=instance.dias_trabajados_efectivos,
                ciclo_completado=False,
                created_by=getattr(instance, '_created_by', None)
            )


@receiver(post_save, sender=EventoLaboral)
def actualizar_periodo_relacionado(sender, instance, **kwargs):
    """
    Signal: Recalcular PeriodoPagado cuando se modifican eventos laborales.
    Asegura que los cálculos se mantengan sincronizados.
    """
    if instance.periodo_relacionado:
        # El evento ya aplica sus efectos en EventoLaboral.save()
        # Este signal maneja casos adicionales de sincronización

        # Recalcular período relacionado para actualizar totales
        periodo = instance.periodo_relacionado

        # Actualizar días efectivos en RegistroTrabajo si existe
        try:
            registro = periodo.registro_trabajo
            # Sincronizar días efectivos
            nuevo_valor_efectivos = periodo.dias_trabajados_efectivos
            if registro.dias_trabajados_efectivos != nuevo_valor_efectivos:
                registro.dias_trabajados_efectivos = nuevo_valor_efectivos
                registro.save(update_fields=['dias_trabajados_efectivos'])
        except RegistroTrabajo.DoesNotExist:
            pass

        # Disparar save del período para recálculos automáticos
        # Usar skip_ciclo_check para evitar loops infinitos
        periodo.save(skip_ciclo_check=True)


@receiver(post_delete, sender=EventoLaboral)
def actualizar_periodo_al_eliminar_evento(sender, instance, **kwargs):
    """
    Signal: Actualizar período cuando se elimina un evento laboral.
    """
    if instance.periodo_relacionado:
        periodo = instance.periodo_relacionado

        # Actualizar días efectivos en RegistroTrabajo
        try:
            registro = periodo.registro_trabajo
            nuevo_valor_efectivos = periodo.dias_trabajados_efectivos
            registro.dias_trabajados_efectivos = nuevo_valor_efectivos
            registro.save(update_fields=['dias_trabajados_efectivos'])
        except RegistroTrabajo.DoesNotExist:
            pass

        # Recalcular período
        periodo.save(skip_ciclo_check=True)


@receiver(pre_save, sender=Trabajador)
def validar_gerente_unico(sender, instance, **kwargs):
    """
    Signal: Validar que solo exista un Gerente General activo en el sistema.
    Se ejecuta antes de guardar para prevenir violaciones.
    """
    # Solo validar si el cargo actual es Gerente General (nivel 1)
    if instance.cargo_actual and instance.cargo_actual.nivel_jerarquico == 1:
        if instance.estado_laboral == 'ACTIVO':
            # Buscar otros Gerentes Generales activos
            otros_gerentes = Trabajador.objects.filter(
                cargo_actual__nivel_jerarquico=1,
                estado_laboral='ACTIVO'
            ).exclude(pk=instance.pk)

            if otros_gerentes.exists():
                gerente_existente = otros_gerentes.first()
                raise ValidationError(
                    f"Ya existe un Gerente General activo: {gerente_existente.nombre_completo}. "
                    f"Solo puede haber un Gerente General activo en el sistema."
                )


@receiver(pre_save, sender=CuentaBancaria)
def validar_cuenta_principal_unica(sender, instance, **kwargs):
    """
    Signal: Validar que solo una cuenta sea principal activa por trabajador.
    Este signal refuerza la validación en clean() para compatibilidad con MySQL.
    """
    if instance.es_principal and instance.activa and instance.trabajador_id:
        otras_principales = CuentaBancaria.objects.filter(
            trabajador=instance.trabajador,
            es_principal=True,
            activa=True
        ).exclude(pk=instance.pk)

        if otras_principales.exists():
            cuenta_existente = otras_principales.first()
            raise ValidationError(
                f"El trabajador ya tiene una cuenta principal activa. "
                f"Banco: {cuenta_existente.banco}, Cuenta: {cuenta_existente.numero_cuenta}"
            )


@receiver(post_save, sender=Pago)
def actualizar_ciclo_al_pagar(sender, instance, **kwargs):
    """
    Signal: Verificar si el ciclo debe marcarse como completado cuando se realiza un pago.
    Este proceso ya está en Pago.save(), pero el signal sirve como backup.
    """
    # El proceso principal ya está en Pago.save() -> PeriodoPagado.save() -> marcar_ciclo_completado()
    # Este signal sirve como verificación adicional
    periodo = instance.periodo_pagado

    if periodo.esta_completamente_pagado:
        try:
            registro = periodo.registro_trabajo
            if not registro.ciclo_completado:
                # Marcar como completado y actualizar fecha_ultima_subida
                registro.ciclo_completado = True
                registro.save(update_fields=['ciclo_completado'])

                # Actualizar fecha_ultima_subida del trabajador para próximo ciclo
                if registro.fecha_retorno:
                    trabajador = periodo.trabajador
                    trabajador.fecha_ultima_subida = registro.fecha_retorno
                    trabajador.save(update_fields=['fecha_ultima_subida'])
        except RegistroTrabajo.DoesNotExist:
            pass


@receiver(post_delete, sender=Pago)
def actualizar_ciclo_al_eliminar_pago(sender, instance, **kwargs):
    """
    Signal: Verificar estado del ciclo cuando se elimina un pago.
    """
    periodo = instance.periodo_pagado

    # Si después de eliminar el pago, el período ya no está completamente pagado
    if not periodo.esta_completamente_pagado:
        try:
            registro = periodo.registro_trabajo
            if registro.ciclo_completado:
                # Marcar como no completado si ya no está pagado completamente
                registro.ciclo_completado = False
                registro.save(update_fields=['ciclo_completado'])
        except RegistroTrabajo.DoesNotExist:
            pass


@receiver(pre_save, sender=Cargo)
def validar_gerente_general_unico_cargo(sender, instance, **kwargs):
    """
    Signal: Validar que solo exista un cargo de Gerente General activo por empresa.
    Este signal refuerza la validación en clean() para compatibilidad con MySQL.
    """
    if instance.nivel_jerarquico == 1 and instance.activo and instance.empresa_id:
        otros_gerentes_cargo = Cargo.objects.filter(
            empresa=instance.empresa,
            nivel_jerarquico=1,
            activo=True
        ).exclude(pk=instance.pk)

        if otros_gerentes_cargo.exists():
            cargo_existente = otros_gerentes_cargo.first()
            raise ValidationError(
                f"Ya existe un Gerente General activo para esta empresa: {cargo_existente.nombre}. "
                f"Solo puede haber un Gerente General activo por empresa."
            )


# Signal para debug y logging (opcional)
@receiver(post_save, sender=RegistroTrabajo)
def log_registro_trabajo_creado(sender, instance, created, **kwargs):
    """
    Signal: Log cuando se crea un nuevo RegistroTrabajo (opcional para debugging).
    """
    if created:
        # Aquí se puede agregar logging si es necesario
        # Por ahora, solo pasa silenciosamente
        pass


# Signal para mantener consistencia en eventos
@receiver(pre_save, sender=EventoLaboral)
def validar_evento_antes_guardar(sender, instance, **kwargs):
    """
    Signal: Validaciones adicionales antes de guardar eventos laborales.
    Complementa las validaciones en EventoLaboral.clean().
    """
    # Validación adicional: si es descuento por jornadas, verificar que no exceda días trabajados
    if instance.tipo == 'descuento' and instance.cantidad_jornadas and instance.periodo_relacionado:
        periodo = instance.periodo_relacionado

        # Verificar que el descuento no haga que los días efectivos sean negativos
        otros_descuentos_jornadas = periodo.eventos_del_periodo.filter(
            tipo='descuento',
            cantidad_jornadas__isnull=False
        ).exclude(pk=instance.pk).aggregate(
            total=models.Sum('cantidad_jornadas')
        )['total'] or 0

        total_descuentos = otros_descuentos_jornadas + instance.cantidad_jornadas

        if total_descuentos > periodo.dias_trabajados_total:
            raise ValidationError(
                f"Los descuentos por jornadas ({total_descuentos}) no pueden exceder "
                f"los días trabajados totales ({periodo.dias_trabajados_total})"
            )