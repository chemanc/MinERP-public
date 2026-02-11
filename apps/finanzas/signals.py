"""
Signals automáticos para el módulo Finanzas de MinERP

Este módulo implementa signals que automatizan la lógica empresarial:
- Actualización automática de estados de socios
- Generación automática de multas por cuotas vencidas
- Creación automática de ingresos por pagos de socios
- Integración con módulo Personal para egresos de nómina
- Recálculo de participaciones y saldos de cuentas
"""

from django.db.models.signals import post_save, pre_save, post_delete, m2m_changed
from django.dispatch import receiver
from django.core.exceptions import ValidationError
from django.db import models
from django.conf import settings
from datetime import date, timedelta
from decimal import Decimal
from .models import (
    Socio, ParticipacionRegistral, ParticipacionNoRegistral, Equipo,
    CuentaFinanciera, Cuota, PagoSocio, MultaSocio, Ingreso, Egreso,
    TipoIngreso, TipoEgreso, DetalleVenta
)


@receiver(post_save, sender=PagoSocio)
def crear_ingreso_automatico_por_pago_socio(sender, instance, created, **kwargs):
    """
    Signal: Crear ingreso automático cuando un socio realiza un pago de cuota.
    Esto mantiene la trazabilidad financiera automáticamente.
    """
    if created:
        # Determinar tipo de ingreso según tipo de cuota
        tipo_cuota = instance.cuota.tipo_cuota
        nombre_tipo_ingreso = "Cuota de Ingreso" if tipo_cuota == 'CUOTA_INGRESO' else "Cuota Impuesta"

        # Buscar o crear tipo de ingreso
        tipo_ingreso, created_tipo = TipoIngreso.objects.get_or_create(
            nombre=nombre_tipo_ingreso,
            defaults={
                'descripcion': f'Ingreso automático por {nombre_tipo_ingreso.lower()}',
                'tipo_principal': 'cuota_ingreso' if tipo_cuota == 'CUOTA_INGRESO' else 'cuota_impuesta',
                'activo': True,
                'created_by': instance.created_by
            }
        )

        # Crear ingreso automático
        Ingreso.objects.create(
            tipo_ingreso=tipo_ingreso,
            fecha=instance.fecha_pago,
            monto_bruto=instance.monto_pagado,
            descripcion=f"Pago de {instance.socio.nombre_completo} - {instance.cuota.get_tipo_cuota_display()}",
            documento_respaldo=f"Pago-{instance.pk}",
            cuenta_destino=instance.cuenta_destino,
            cuota_relacionada=instance.cuota,
            created_by=instance.created_by
        )


@receiver(post_save, sender=PagoSocio)
@receiver(post_delete, sender=PagoSocio)
def actualizar_estado_socio_por_pago(sender, instance, **kwargs):
    """
    Signal: Actualizar automáticamente el estado del socio cuando cambian sus pagos.
    """
    socio = instance.socio
    socio.actualizar_estado_automatico()
    socio.save(update_fields=['estado_socio'])


@receiver(post_save, sender=MultaSocio)
def actualizar_estado_socio_por_multa(sender, instance, **kwargs):
    """
    Signal: Actualizar estado del socio cuando se crea o paga una multa.
    """
    socio = instance.socio
    socio.actualizar_estado_automatico()
    socio.save(update_fields=['estado_socio'])


@receiver(post_save, sender=ParticipacionRegistral)
@receiver(post_save, sender=ParticipacionNoRegistral)
@receiver(post_delete, sender=ParticipacionRegistral)
@receiver(post_delete, sender=ParticipacionNoRegistral)
def recalcular_participaciones_socio(sender, instance, **kwargs):
    """
    Signal: Recalcular automáticamente porcentajes cuando cambian participaciones.
    Esto asegura que los cálculos siempre estén actualizados.
    """
    # El porcentaje se calcula dinámicamente en la property,
    # pero podemos disparar validaciones si es necesario
    socio = instance.socio

    # Validar que el total de participaciones de todos los socios no exceda 100%
    # (Esta validación se puede implementar aquí o en un comando de management)
    pass


@receiver(pre_save, sender=ParticipacionNoRegistral)
def validar_acciones_equipo_antes_guardar(sender, instance, **kwargs):
    """
    Signal: Validar que las acciones no registrales no excedan el total del equipo.
    """
    if instance.equipo_id:
        otras_participaciones = ParticipacionNoRegistral.objects.filter(
            equipo=instance.equipo,
            activa=True
        ).exclude(pk=instance.pk).aggregate(total=models.Sum('cantidad_acciones'))['total'] or 0

        total_con_esta = otras_participaciones + instance.cantidad_acciones

        if total_con_esta > instance.equipo.acciones_no_registrales_totales:
            raise ValidationError(
                f"Las acciones asignadas ({total_con_esta}) exceden el total disponible "
                f"del equipo {instance.equipo.nombre} ({instance.equipo.acciones_no_registrales_totales})"
            )


@receiver(post_save, sender=DetalleVenta)
def crear_ingreso_automatico_por_venta(sender, instance, created, **kwargs):
    """
    Signal: Crear ingreso automático cuando se registra una venta de mineral.
    Se crea por el beneficio neto (no el monto bruto).
    """
    if created:
        # Buscar o crear tipo de ingreso para ventas
        tipo_ingreso_venta, created_tipo = TipoIngreso.objects.get_or_create(
            nombre="Venta de Mineral",
            defaults={
                'descripcion': 'Ingreso automático por venta de mineral',
                'tipo_principal': 'venta_mineral',
                'requiere_detalle_venta': True,
                'activo': True,
                'created_by': instance.created_by
            }
        )

        # Buscar cuenta general como default (o la primera cuenta activa)
        cuenta_destino = CuentaFinanciera.objects.filter(
            tipo_cuenta='CUENTA_GENERAL',
            activa=True
        ).first()

        if not cuenta_destino:
            cuenta_destino = CuentaFinanciera.objects.filter(activa=True).first()

        if cuenta_destino:
            # Crear ingreso por el beneficio neto
            Ingreso.objects.create(
                tipo_ingreso=tipo_ingreso_venta,
                fecha=instance.fecha_venta,
                monto_bruto=instance.beneficio_neto,
                descripcion=f"Venta {instance.tipo_procesamiento} en {instance.lugar_venta}",
                documento_respaldo=f"Venta-{instance.pk}",
                cuenta_destino=cuenta_destino,
                venta_relacionada=instance,
                created_by=instance.created_by
            )


def generar_multas_automaticas():
    """
    Función para generar multas automáticas por cuotas vencidas.
    Debe ejecutarse diariamente (por ejemplo, vía management command o cron).
    """
    hoy = date.today()
    ayer = hoy - timedelta(days=1)

    # Buscar cuotas que vencieron ayer
    cuotas_vencidas = Cuota.objects.filter(
        fecha_vencimiento=ayer,
        activa=True
    )

    for cuota in cuotas_vencidas:
        # Revisar cada participante de la cuota
        for socio in cuota.participantes.all():
            # Verificar si el socio pagó completamente
            pagos_realizados = PagoSocio.objects.filter(
                socio=socio,
                cuota=cuota
            ).aggregate(total=models.Sum('monto_pagado'))['total'] or 0

            # Si no pagó completamente, generar multa
            if pagos_realizados < cuota.valor_cuota:
                # Verificar que no exista ya una multa para este socio/cuota
                multa_existente = MultaSocio.objects.filter(
                    socio=socio,
                    cuota=cuota
                ).exists()

                if not multa_existente:
                    # Crear multa automática usando configuración de la empresa
                    from .models import ConfiguracionEmpresa
                    config = ConfiguracionEmpresa.get_configuracion()
                    monto_multa = config.monto_multa_fijo

                    MultaSocio.objects.create(
                        socio=socio,
                        cuota=cuota,
                        fecha_aplicacion=hoy,
                        monto_multa=monto_multa,
                        created_by_id=1  # Usuario del sistema
                    )


@receiver(post_save, sender=MultaSocio)
def crear_ingreso_por_pago_multa(sender, instance, **kwargs):
    """
    Signal: Crear ingreso cuando se paga una multa.
    """
    # Solo si la multa se marcó como pagada y tiene cuenta destino
    if instance.pagada and instance.cuenta_destino and instance.fecha_pago_multa:
        # Verificar que no exista ya un ingreso por esta multa
        ingreso_existente = Ingreso.objects.filter(
            descripcion__contains=f"Multa-{instance.pk}"
        ).exists()

        if not ingreso_existente:
            # Buscar o crear tipo de ingreso para multas
            tipo_ingreso_multa, created = TipoIngreso.objects.get_or_create(
                nombre="Multa por Atraso",
                defaults={
                    'descripcion': 'Ingreso por pago de multas de cuotas',
                    'tipo_principal': 'otros',
                    'activo': True,
                    'created_by_id': 1
                }
            )

            # Crear ingreso por la multa
            Ingreso.objects.create(
                tipo_ingreso=tipo_ingreso_multa,
                fecha=instance.fecha_pago_multa,
                monto_bruto=instance.monto_multa,
                descripcion=f"Pago multa {instance.socio.nombre_completo} - {instance.cuota.get_tipo_cuota_display()}",
                documento_respaldo=f"Multa-{instance.pk}",
                cuenta_destino=instance.cuenta_destino,
                created_by_id=1
            )


# INTEGRACIÓN CON MÓDULO PERSONAL
@receiver(post_save, sender='personal.PeriodoPagado')
def crear_egreso_automatico_por_nomina(sender, instance, **kwargs):
    """
    Signal: Crear egreso automático cuando se completa un período de nómina.
    Integración con módulo Personal.
    """
    # Solo crear egreso si el período está completamente pagado
    if instance.esta_completamente_pagado:
        # Verificar que no exista ya un egreso para este período
        egreso_existente = Egreso.objects.filter(
            periodo_personal_relacionado=instance
        ).exists()

        if not egreso_existente:
            # Buscar cuenta de personal (CAJA_PERSONAL)
            cuenta_personal = CuentaFinanciera.objects.filter(
                tipo_cuenta='CAJA_PERSONAL',
                activa=True
            ).first()

            if cuenta_personal:
                # Buscar o crear tipo de egreso para nómina
                tipo_egreso_nomina, created = TipoEgreso.objects.get_or_create(
                    nombre="Pago de Nómina",
                    defaults={
                        'descripcion': 'Egreso automático por pagos de personal',
                        'cuenta_predeterminada': cuenta_personal,
                        'requiere_autorizacion': True,
                        'activo': True,
                        'created_by_id': 1
                    }
                )

                # Validar saldo suficiente
                if cuenta_personal.validar_saldo_para_egreso(instance.monto_total_a_pagar):
                    # Crear egreso automático
                    Egreso.objects.create(
                        tipo_egreso=tipo_egreso_nomina,
                        fecha=date.today(),
                        monto=instance.monto_total_a_pagar,
                        descripcion=f"Nómina {instance.trabajador.nombre_completo} - {instance.fecha_inicio_trabajo} a {instance.fecha_fin_trabajo}",
                        documento_respaldo=f"Nomina-{instance.pk}",
                        cuenta_origen=cuenta_personal,
                        proveedor=instance.trabajador.nombre_completo,
                        autorizado_por_id=1,  # Usuario del sistema
                        periodo_personal_relacionado=instance,
                        created_by_id=1
                    )


@receiver(pre_save, sender=Egreso)
def validar_saldo_suficiente_egreso(sender, instance, **kwargs):
    """
    Signal: Validar saldo suficiente antes de crear/editar egreso.
    """
    if instance.cuenta_origen_id:
        if not instance.cuenta_origen.validar_saldo_para_egreso(instance.monto):
            raise ValidationError(
                f"Saldo insuficiente en {instance.cuenta_origen.nombre}. "
                f"Saldo actual: S/{instance.cuenta_origen.saldo_actual:.2f}, "
                f"Egreso solicitado: S/{instance.monto:.2f}"
            )


@receiver(pre_save, sender=Cuota)
def validar_participantes_cuota(sender, instance, **kwargs):
    """
    Signal: Validar que solo socios activos puedan ser asignados a cuotas.
    """
    # Esta validación se hace en post_save porque M2M no está disponible en pre_save
    pass


@receiver(m2m_changed, sender=Cuota.participantes.through)
def validar_socios_activos_en_cuota(sender, instance, action, pk_set, **kwargs):
    """
    Signal: Validar que solo socios activos sean asignados a cuotas.
    """
    if action in ['pre_add']:
        if pk_set:
            socios_inactivos = Socio.objects.filter(
                pk__in=pk_set,
                activo=False
            )

            if socios_inactivos.exists():
                nombres_inactivos = ", ".join([s.nombre_completo for s in socios_inactivos])
                raise ValidationError(
                    f"No se pueden asignar socios inactivos a la cuota: {nombres_inactivos}"
                )


# Comando para ejecutar tareas diarias
def ejecutar_tareas_diarias_finanzas():
    """
    Función que ejecuta todas las tareas diarias del módulo finanzas.
    Debe llamarse desde un management command.
    """
    # Generar multas automáticas
    generar_multas_automaticas()

    # Aquí se pueden agregar otras tareas diarias como:
    # - Recordatorios de cuotas próximas a vencer
    # - Cálculos de intereses
    # - Reportes automáticos
    # - etc.


# Signal para logging y auditoría (opcional)
@receiver(post_save, sender=Socio)
def log_cambio_estado_socio(sender, instance, **kwargs):
    """
    Signal: Log cuando cambia el estado de un socio (opcional para auditoría).
    """
    if hasattr(instance, '_original_estado') and instance._original_estado != instance.estado_socio:
        # Aquí se puede implementar logging específico
        # print(f"Socio {instance.nombre_completo} cambió de {instance._original_estado} a {instance.estado_socio}")
        pass


@receiver(pre_save, sender=Socio)
def guardar_estado_original_socio(sender, instance, **kwargs):
    """
    Signal: Guardar estado original del socio para detectar cambios.
    """
    if instance.pk:
        try:
            original = Socio.objects.get(pk=instance.pk)
            instance._original_estado = original.estado_socio
        except Socio.DoesNotExist:
            instance._original_estado = None