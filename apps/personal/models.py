"""
Modelos para el módulo de Personal de MinERP

Este módulo implementa la gestión completa de recursos humanos con tracking
en tiempo real, sistema de regímenes laborales complejos, y cálculos
dinámicos de pagos según las especificaciones del negocio minero.
"""

from decimal import Decimal
from datetime import date, timedelta
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.conf import settings


class RegimenLaboral(models.Model):
    """
    Régimen laboral que define los ciclos de trabajo y descanso.
    Ej: 24x6 (24 días trabajo, 6 días descanso)
    Ej: 20x0 (Régimen perpetuo - 20 días trabajo continuo, ciclo se reinicia)
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='regimenes_laborales')

    nombre = models.CharField(max_length=50, help_text="Ej: 24x6, 10x5, 20x0 (perpetuo)")
    dias_trabajo = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        help_text="Días de trabajo en el ciclo (mínimo 1)"
    )
    dias_descanso = models.PositiveIntegerField(
        default=0,
        help_text="Días de descanso en el ciclo (0 = régimen perpetuo)"
    )
    descripcion = models.TextField(blank=True)
    activo = models.BooleanField(default=True)

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='regimenes_creados')

    class Meta:
        verbose_name = "Régimen Laboral"
        verbose_name_plural = "Regímenes Laborales"
        ordering = ['empresa', 'nombre']
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'nombre'], name='unique_regimen_por_empresa')
        ]

    def __str__(self):
        if self.dias_descanso == 0:
            return f"{self.nombre} ({self.dias_trabajo} trabajo continuo - PERPETUO)"
        return f"{self.nombre} ({self.dias_trabajo} trabajo / {self.dias_descanso} descanso)"

    @property
    def dias_totales(self):
        """Total de días en el ciclo completo"""
        return self.dias_trabajo + self.dias_descanso

    @property
    def es_perpetuo(self):
        """Retorna True si el régimen es perpetuo (0 días de descanso)"""
        return self.dias_descanso == 0


class Cargo(models.Model):
    """
    Cargo laboral sin sueldo directo.
    El sueldo se maneja a través de HistorialSueldo como fuente única.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='cargos')

    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True)
    NIVELES_JERARQUICOS = [
        (1, 'Gerente General'),
        (2, 'Gerente de Área'),
        (3, 'Encargado de Área'),
        (4, 'Trabajador de Área'),
        (5, 'Trabajador Minero'),
        (6, 'Personal Adicional'),
        (7, 'Otros'),
    ]

    nivel_jerarquico = models.PositiveIntegerField(
        choices=NIVELES_JERARQUICOS,
        default=5,
        help_text="1=Gerente General, 2=Gerente de Área, 3=Encargado de Área, 4=Trabajador de Área, 5=Trabajador Minero, 6=Personal Adicional, 7=Otros"
    )
    activo = models.BooleanField(default=True)

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='cargos_creados')

    class Meta:
        verbose_name = "Cargo"
        verbose_name_plural = "Cargos"
        ordering = ['empresa', 'nivel_jerarquico', 'nombre']
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'nombre'], name='unique_cargo_por_empresa'),
            # Validación de Gerente General único se maneja en clean() (MySQL no soporta UniqueConstraint con condition)
        ]

    def __str__(self):
        return self.nombre

    def clean(self):
        """Validaciones personalizadas"""
        if self.nivel_jerarquico < 1 or self.nivel_jerarquico > 7:
            raise ValidationError("El nivel jerárquico debe estar entre 1 y 7")

        # Solo puede haber un Gerente General activo por empresa
        if self.nivel_jerarquico == 1 and self.activo and self.empresa_id:
            gerente_existente = Cargo.objects.filter(
                empresa=self.empresa,
                nivel_jerarquico=1,
                activo=True
            ).exclude(pk=self.pk).first()

            if gerente_existente:
                raise ValidationError(
                    f"Ya existe un Gerente General activo para esta empresa: {gerente_existente.nombre}. "
                    "Solo puede haber un Gerente General activo por empresa."
                )

    @property
    def get_nivel_display_completo(self):
        """Devuelve el nivel jerárquico con su nombre completo"""
        return f"{self.nivel_jerarquico} - {self.get_nivel_jerarquico_display()}"


class HistorialSueldo(models.Model):
    """
    Historial de sueldos por cargo - ÚNICA FUENTE DE VERDAD para sueldos.
    Permite gestionar aumentos salariales con fechas de vigencia.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='historiales_sueldo')

    MOTIVOS_CHOICES = [
        ('creacion_inicial', 'Creación Inicial'),
        ('aumento_general', 'Aumento General'),
        ('inflacion', 'Ajuste por Inflación'),
        ('mejora_productividad', 'Mejora de Productividad'),
        ('revision_anual', 'Revisión Anual'),
        ('otro', 'Otro Motivo'),
    ]

    cargo = models.ForeignKey(Cargo, on_delete=models.CASCADE, related_name='historial_sueldos')
    sueldo_anterior = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Sueldo anterior (null para creación inicial)"
    )
    sueldo_actual = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Sueldo vigente desde la fecha de vigencia"
    )
    fecha_vigencia = models.DateField(
        help_text="Fecha desde la cual aplica este sueldo"
    )
    motivo = models.CharField(max_length=30, choices=MOTIVOS_CHOICES)
    observaciones = models.TextField(blank=True)

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='historiales_sueldo_creados')

    class Meta:
        verbose_name = "Historial de Sueldo"
        verbose_name_plural = "Historiales de Sueldos"
        ordering = ['-fecha_vigencia']
        unique_together = ['cargo', 'fecha_vigencia']
        indexes = [
            models.Index(fields=['cargo', '-fecha_vigencia'], name='idx_historial_sueldo_lookup'),
        ]

    def __str__(self):
        return f"{self.cargo.nombre} - S/{self.sueldo_actual} (desde {self.fecha_vigencia})"

    def clean(self):
        """Validaciones personalizadas"""
        if self.sueldo_anterior is not None and self.sueldo_anterior == self.sueldo_actual:
            raise ValidationError("El sueldo actual debe ser diferente al anterior")

    @classmethod
    def obtener_sueldo_vigente(cls, cargo, fecha_pago):
        """
        FUNCIÓN CENTRAL para obtener sueldo vigente.
        Esta es la ÚNICA función que debe usarse para obtener sueldos.
        """
        ultimo_cambio = cls.objects.filter(
            cargo=cargo,
            fecha_vigencia__lte=fecha_pago
        ).order_by('-fecha_vigencia').first()

        if not ultimo_cambio:
            raise ValueError(f"No hay historial de sueldo para el cargo {cargo.nombre}")

        return ultimo_cambio.sueldo_actual


class Trabajador(models.Model):
    """
    Trabajador con tracking en tiempo real de su estado laboral.
    El dashboard calcula dinámicamente fechas y estados basándose en fecha_ultima_subida.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='trabajadores')

    ESTADOS_LABORALES = [
        ('ACTIVO', 'Activo'),
        ('RETIRADO_INCOMPLETO', 'Retirado Incompleto'),
        ('RETIRADO_COMPLETO', 'Retirado Completo'),
        ('REINTEGRABLE', 'Reintegrable'),
        ('INACTIVO', 'Inactivo'),
    ]

    # Datos personales
    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)
    dni = models.CharField(max_length=8)
    fecha_nacimiento = models.DateField(null=True, blank=True)
    telefono = models.CharField(max_length=20, blank=True)
    direccion = models.TextField(blank=True)

    # Datos laborales
    fecha_contratacion = models.DateField(help_text="Fecha de primera contratación")
    fecha_inicio_labores = models.DateField(help_text="Fecha de inicio de labores actuales")
    estado_laboral = models.CharField(max_length=25, choices=ESTADOS_LABORALES, default='ACTIVO')
    fecha_retiro = models.DateField(null=True, blank=True)
    motivo_retiro = models.TextField(blank=True)

    # Relaciones laborales actuales
    cargo_actual = models.ForeignKey(
        Cargo,
        on_delete=models.PROTECT,
        related_name='trabajadores',
        help_text="Cargo actual del trabajador"
    )
    regimen_actual = models.ForeignKey(
        RegimenLaboral,
        on_delete=models.PROTECT,
        related_name='trabajadores',
        help_text="Régimen laboral actual"
    )

    # Campo crítico para tracking en tiempo real
    fecha_ultima_subida = models.DateField(
        null=True,
        blank=True,
        help_text="FUENTE ÚNICA para cálculo de estado actual y fechas proyectadas. Se establece automáticamente como fecha_inicio_labores"
    )

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='trabajadores_creados')

    class Meta:
        verbose_name = "Trabajador"
        verbose_name_plural = "Trabajadores"
        ordering = ['empresa', 'apellidos', 'nombres']
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'dni'], name='unique_dni_por_empresa')
        ]
        indexes = [
            models.Index(fields=['estado_laboral', 'cargo_actual'], name='idx_trabajador_estado_cargo'),
            models.Index(fields=['dni'], name='idx_trabajador_dni'),
        ]

    def __str__(self):
        return f"{self.apellidos}, {self.nombres} ({self.dni})"

    @property
    def nombre_completo(self):
        """Nombre completo del trabajador"""
        return f"{self.nombres} {self.apellidos}"

    def clean(self):
        """Validaciones personalizadas"""
        # Validación básica de fechas
        if self.fecha_retiro and self.fecha_retiro < self.fecha_contratacion:
            raise ValidationError("La fecha de retiro no puede ser anterior a la fecha de contratación")

        if self.fecha_inicio_labores < self.fecha_contratacion:
            raise ValidationError("La fecha de inicio de labores no puede ser anterior a la fecha de contratación")

        # Validación de estado laboral
        if self.estado_laboral in ['RETIRADO_INCOMPLETO', 'RETIRADO_COMPLETO', 'INACTIVO'] and not self.fecha_retiro:
            raise ValidationError("Los trabajadores retirados deben tener fecha de retiro")

        # Validar que trabajador esté ACTIVO para operaciones críticas
        if hasattr(self, '_validar_activo_requerido') and self._validar_activo_requerido:
            if self.estado_laboral != 'ACTIVO':
                raise ValidationError("El trabajador debe estar ACTIVO para esta operación")

    # Métodos para cálculos dinámicos en tiempo real
    def get_estado_actual_calculado(self):
        """
        Calcula el estado actual del trabajador basándose en el último RegistroTrabajo.
        Usa las fechas exactas registradas en lugar de calcular proyecciones.
        """
        if self.estado_laboral != 'ACTIVO':
            return {
                'estado': self.estado_laboral,
                'descripcion': self.get_estado_laboral_display(),
                'dias_transcurridos': None,
                'dia_ciclo': None,
                'total_dias_ciclo': None
            }

        # Obtener el último registro de trabajo (más reciente)
        ultimo_registro = self.registros_trabajo.order_by('-fecha_subida').first()

        if not ultimo_registro:
            return {
                'estado': 'SIN_REGISTRO',
                'descripcion': '⚠️ Sin registro de trabajo',
                'dias_transcurridos': None,
                'dia_ciclo': None,
                'total_dias_ciclo': None,
                'fase': 'sin_datos'
            }

        hoy = date.today()

        # Si el ciclo está completado, verificar si proyectar nuevo ciclo
        if ultimo_registro.ciclo_completado:
            if hoy >= ultimo_registro.fecha_retorno:
                # Intentar obtener proyección del nuevo ciclo
                ciclo_proyectado = self.get_ciclo_proyectado()

                if ciclo_proyectado:
                    # El trabajador ya debería estar en nuevo ciclo
                    fecha_subida = ciclo_proyectado['fecha_subida']
                    fecha_bajada = ciclo_proyectado['fecha_bajada_proyectada']
                    fecha_inicio_descanso = ciclo_proyectado['fecha_inicio_descanso']
                    fecha_fin_descanso = ciclo_proyectado['fecha_fin_descanso']

                    # Determinar fase del ciclo proyectado
                    if hoy <= fecha_bajada:
                        # TRABAJANDO (proyectado)
                        dia_ciclo = (hoy - fecha_subida).days + 1
                        total_dias = (fecha_bajada - fecha_subida).days + 1
                        return {
                            'estado': 'TRABAJANDO',
                            'descripcion': f'🟢 Trabajando día {dia_ciclo}/{total_dias} (ciclo proyectado)',
                            'dia_ciclo': dia_ciclo,
                            'total_dias_ciclo': total_dias,
                            'fase': 'trabajo',
                            'es_proyeccion': True
                        }
                    elif hoy <= fecha_fin_descanso:
                        # DESCANSANDO (proyectado)
                        dia_ciclo = (hoy - fecha_inicio_descanso).days + 1
                        total_dias = (fecha_fin_descanso - fecha_inicio_descanso).days + 1
                        return {
                            'estado': 'DESCANSANDO',
                            'descripcion': f'🔵 Descansando día {dia_ciclo}/{total_dias} (ciclo proyectado)',
                            'dia_ciclo': dia_ciclo,
                            'total_dias_ciclo': total_dias,
                            'fase': 'descanso',
                            'es_proyeccion': True
                        }

                # Si no hay proyección, mantener estado original CICLO_COMPLETADO
                return {
                    'estado': 'CICLO_COMPLETADO',
                    'descripcion': f'✅ Ciclo completado - Listo para nuevo ciclo desde {ultimo_registro.fecha_retorno}',
                    'dias_transcurridos': (hoy - ultimo_registro.fecha_retorno).days,
                    'dia_ciclo': None,
                    'total_dias_ciclo': None,
                    'fase': 'completado'
                }
            else:
                # Aún está en descanso post-pago
                dia_descanso = (hoy - ultimo_registro.fecha_inicio_descanso).days + 1
                dias_descanso_total = (ultimo_registro.fecha_fin_descanso - ultimo_registro.fecha_inicio_descanso).days + 1
                return {
                    'estado': 'DESCANSANDO',
                    'descripcion': f'Descansando día {dia_descanso}/{dias_descanso_total}',
                    'dias_transcurridos': (hoy - ultimo_registro.fecha_subida).days,
                    'dia_ciclo': dia_descanso,
                    'total_dias_ciclo': dias_descanso_total,
                    'fase': 'descanso'
                }

        # Ciclo no completado - determinar fase actual
        if hoy <= ultimo_registro.fecha_bajada:
            # Está trabajando
            dia_actual = (hoy - ultimo_registro.fecha_subida).days + 1
            dias_trabajo_total = (ultimo_registro.fecha_bajada - ultimo_registro.fecha_subida).days + 1
            return {
                'estado': 'TRABAJANDO',
                'descripcion': f'Trabajando día {dia_actual}/{dias_trabajo_total}',
                'dias_transcurridos': dia_actual - 1,
                'dia_ciclo': dia_actual,
                'total_dias_ciclo': dias_trabajo_total,
                'fase': 'trabajo'
            }
        elif hoy <= ultimo_registro.fecha_fin_descanso:
            # Está descansando
            dia_descanso = (hoy - ultimo_registro.fecha_inicio_descanso).days + 1
            dias_descanso_total = (ultimo_registro.fecha_fin_descanso - ultimo_registro.fecha_inicio_descanso).days + 1
            return {
                'estado': 'DESCANSANDO',
                'descripcion': f'Descansando día {dia_descanso}/{dias_descanso_total}',
                'dias_transcurridos': (hoy - ultimo_registro.fecha_subida).days,
                'dia_ciclo': dia_descanso,
                'total_dias_ciclo': dias_descanso_total,
                'fase': 'descanso'
            }
        else:
            # Ha pasado la fecha de retorno pero el ciclo no está marcado como completado
            # Probablemente faltan pagos
            dias_retraso = (hoy - ultimo_registro.fecha_retorno).days
            return {
                'estado': 'PENDIENTE_PAGO',
                'descripcion': f'⏳ Pendiente de completar pagos (retorno esperado: {ultimo_registro.fecha_retorno}, hace {dias_retraso} días)',
                'dias_transcurridos': (hoy - ultimo_registro.fecha_subida).days,
                'dia_ciclo': None,
                'total_dias_ciclo': None,
                'fase': 'pendiente'
            }

    def get_ciclo_proyectado(self):
        """
        Proyecta el ciclo actual asumiendo que el trabajador subió según lo planeado.

        Prioridad:
        1. Si existe EventoLaboral 'modificacion_subida' reciente → usar nueva_fecha_subida
        2. Si no → usar fecha_retorno del último RegistroTrabajo completado

        Retorna dict con fechas proyectadas del nuevo ciclo o None si no aplica.
        """
        from datetime import timedelta

        # 1. Validar que sea ACTIVO
        if self.estado_laboral != 'ACTIVO':
            return None

        # 2. Obtener último RegistroTrabajo completado
        ultimo_registro = self.registros_trabajo.filter(
            ciclo_completado=True
        ).order_by('-fecha_retorno').first()

        if not ultimo_registro:
            return None

        # 3. Verificar si existe evento 'modificacion_subida' DESPUÉS de fecha_retorno
        evento_modificacion = self.eventos_laborales.filter(
            tipo='modificacion_subida',
            fecha__gte=ultimo_registro.fecha_retorno
        ).order_by('-fecha').first()

        # 4. Determinar fecha_subida_real
        if evento_modificacion and evento_modificacion.nueva_fecha_subida:
            fecha_subida_real = evento_modificacion.nueva_fecha_subida
        else:
            fecha_subida_real = ultimo_registro.fecha_retorno

        # 5. Solo proyectar si hoy >= fecha_subida_real
        hoy = date.today()
        if hoy < fecha_subida_real:
            return None  # Aún no ha subido

        # 6. Calcular fechas del nuevo ciclo basado en regimen_actual
        regimen = self.regimen_actual
        dias_trabajo = regimen.dias_trabajo
        dias_descanso = regimen.dias_descanso

        fecha_bajada_proyectada = fecha_subida_real + timedelta(days=dias_trabajo - 1)
        fecha_inicio_descanso = fecha_bajada_proyectada + timedelta(days=1)
        fecha_fin_descanso = fecha_inicio_descanso + timedelta(days=dias_descanso - 1)
        fecha_retorno_proyectada = fecha_fin_descanso + timedelta(days=1)

        # 7. Calcular días trabajados (hasta hoy o hasta bajada)
        if hoy <= fecha_bajada_proyectada:
            dias_trabajados = (hoy - fecha_subida_real).days + 1
        else:
            dias_trabajados = dias_trabajo

        # 8. Retornar estructura completa
        return {
            'fecha_subida': fecha_subida_real,
            'fecha_bajada_proyectada': fecha_bajada_proyectada,
            'fecha_inicio_descanso': fecha_inicio_descanso,
            'fecha_fin_descanso': fecha_fin_descanso,
            'fecha_retorno_proyectada': fecha_retorno_proyectada,
            'proximo_pago_proyectado': fecha_inicio_descanso,
            'es_proyeccion': True,  # Flag para distinguir de datos reales
            'dias_trabajados': dias_trabajados,
            'total_dias_trabajo': dias_trabajo
        }

    def get_fechas_proyectadas(self):
        """
        Obtiene las fechas del ciclo actual del trabajador.

        Prioridad:
        1. Si tiene RegistroTrabajo NO completado → usar datos reales
        2. Si ciclo completado pero ya pasó fecha_retorno → proyectar nuevo ciclo
        3. Si no aplica → None
        """
        if self.estado_laboral != 'ACTIVO':
            return None

        # 1. Obtener último RegistroTrabajo
        ultimo_registro = self.registros_trabajo.order_by('-fecha_subida').first()

        if not ultimo_registro:
            return None

        # 2. Si el ciclo NO está completado, usar datos del registro actual
        if not ultimo_registro.ciclo_completado:
            return {
                'fecha_subida': ultimo_registro.fecha_subida,
                'fecha_bajada_proyectada': ultimo_registro.fecha_bajada,
                'fecha_inicio_descanso': ultimo_registro.fecha_inicio_descanso,
                'fecha_fin_descanso': ultimo_registro.fecha_fin_descanso,
                'fecha_retorno_proyectada': ultimo_registro.fecha_retorno,
                'proximo_pago_proyectado': ultimo_registro.fecha_inicio_descanso,
                'es_proyeccion': False
            }

        # 3. Si ciclo completado, intentar proyectar nuevo ciclo
        ciclo_proyectado = self.get_ciclo_proyectado()

        # 4. Retornar proyección si existe, sino None
        return ciclo_proyectado

    def get_sueldo_vigente_actual(self):
        """
        Obtiene el sueldo vigente actual del trabajador usando la función central.
        """
        return HistorialSueldo.obtener_sueldo_vigente(self.cargo_actual, date.today())

    def puede_reintegrarse(self):
        """
        Determina si el trabajador puede reintegrarse basándose en su estado.
        """
        return self.estado_laboral == 'REINTEGRABLE'

    def save(self, *args, **kwargs):
        """
        Al guardar trabajador, establecer fecha_ultima_subida automáticamente
        si está activo y no tiene fecha establecida.
        """
        # Si el trabajador es ACTIVO pero no tiene fecha_ultima_subida, usar fecha_inicio_labores
        if (self.estado_laboral == 'ACTIVO' and not self.fecha_ultima_subida):
            self.fecha_ultima_subida = self.fecha_inicio_labores

        super().save(*args, **kwargs)


class CuentaBancaria(models.Model):
    """
    Cuentas bancarias del trabajador (máximo 3 por trabajador).
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='cuentas_bancarias')

    TIPOS_CUENTA = [
        ('AHORROS', 'Cuenta de Ahorros'),
        ('CORRIENTE', 'Cuenta Corriente'),
        ('DETRACCIONES', 'Cuenta de Detracciones'),
    ]

    trabajador = models.ForeignKey(Trabajador, on_delete=models.CASCADE, related_name='cuentas_bancarias')
    banco = models.CharField(max_length=50)
    numero_cuenta = models.CharField(max_length=20)
    cci = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="CCI",
        help_text="Código de Cuenta Interbancaria (CCI)"
    )
    tipo_cuenta = models.CharField(max_length=15, choices=TIPOS_CUENTA)
    es_principal = models.BooleanField(default=False, help_text="Cuenta principal para pagos")
    activa = models.BooleanField(default=True)

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='cuentas_creadas')

    class Meta:
        verbose_name = "Cuenta Bancaria"
        verbose_name_plural = "Cuentas Bancarias"
        ordering = ['empresa', 'trabajador']
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'banco', 'numero_cuenta'], name='unique_cuenta_bancaria_por_empresa'),
            # Validación de cuenta principal única se maneja en clean() y signal (MySQL no soporta UniqueConstraint con condition)
        ]

    def __str__(self):
        return f"{self.banco} - {self.numero_cuenta} ({self.trabajador.nombre_completo})"

    def clean(self):
        """Validaciones de cuenta bancaria"""
        if self.trabajador_id:
            # Validar máximo 3 cuentas por trabajador
            cuentas_existentes = CuentaBancaria.objects.filter(
                trabajador=self.trabajador,
                activa=True
            ).exclude(pk=self.pk).count()

            if cuentas_existentes >= 3:
                raise ValidationError("Un trabajador no puede tener más de 3 cuentas bancarias activas")

            # Validar que solo una cuenta sea principal
            if self.es_principal:
                otra_principal = CuentaBancaria.objects.filter(
                    trabajador=self.trabajador,
                    es_principal=True,
                    activa=True
                ).exclude(pk=self.pk).first()

                if otra_principal:
                    raise ValidationError(f"Ya existe una cuenta principal: {otra_principal.banco} - {otra_principal.numero_cuenta}")


class EventoLaboral(models.Model):
    """
    Eventos que modifican pagos o alteran ciclos de trabajo.
    Incluye bonos temporales, ascensos, descuentos, jornadas extra y dobles turnos.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='eventos_laborales')

    TIPOS_EVENTO = [
        ('bono_temporal', 'Bono Temporal'),
        ('ascenso_permanente', 'Ascenso Permanente'),
        ('cambio_regimen', 'Cambio de Régimen'),
        ('descuento', 'Descuento/Penalización'),
        ('modificacion_subida', 'Modificación de Subida'),
        ('venta_descanso', 'Venta de Descanso'),
        ('jornadas_extra', 'Jornadas Extra'),
        ('regada_adicional', 'Regada Adicional (Ciclo Extra)'),
    ]

    trabajador = models.ForeignKey(Trabajador, on_delete=models.CASCADE, related_name='eventos_laborales')
    tipo = models.CharField(max_length=20, choices=TIPOS_EVENTO)
    fecha = models.DateField(help_text="Fecha del evento")
    descripcion = models.TextField(help_text="Descripción del evento")

    # Para bonos, descuentos y pagos adicionales
    monto_ajuste = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Monto a sumar (bonos) o restar (descuentos) del pago. Para descuentos por jornadas, usar cantidad_jornadas"
    )

    # Para ascensos permanentes
    nuevo_cargo = models.ForeignKey(
        Cargo,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='eventos_ascenso',
        help_text="Nuevo cargo para ascensos"
    )

    # Para cambios de régimen
    nuevo_regimen = models.ForeignKey(
        'RegimenLaboral',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='eventos_cambio_regimen',
        help_text="Nuevo régimen para cambios de régimen laboral"
    )

    # Para jornadas extra, dobles turnos y descuentos por jornadas
    cantidad_jornadas = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.1')), MaxValueValidator(Decimal('10.0'))],
        help_text="Cantidad de jornadas: jornadas extra, dobles turnos, o jornadas a descontar"
    )

    # Para dobles turnos (justificación obligatoria)
    justificacion = models.TextField(
        blank=True,
        help_text="Justificación obligatoria para dobles turnos"
    )

    # Para regreso pronto (nueva fecha de subida)
    nueva_fecha_subida = models.DateField(
        null=True,
        blank=True,
        help_text="Nueva fecha de subida para regreso pronto"
    )

    # Para bonos temporales - duración del bono
    duracion_bono_dias = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Duración del bono en días (vacío = todo el ciclo)"
    )

    # Para venta de descanso - regenerar ciclo
    regenera_ciclo = models.BooleanField(
        default=False,
        help_text="Si vende descanso, regenera el ciclo (día 25 = nuevo día 1)"
    )

    # Relación opcional con periodo pagado
    periodo_relacionado = models.ForeignKey(
        'PeriodoPagado',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='eventos_asociados',
        help_text="Periodo de trabajo al que está asociado este evento (opcional)"
    )

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='eventos_creados')

    class Meta:
        verbose_name = "Evento Laboral"
        verbose_name_plural = "Eventos Laborales"
        ordering = ['empresa', '-fecha', '-created_at']
        indexes = [
            models.Index(fields=['trabajador', 'periodo_relacionado'], name='idx_evento_trabajador_periodo'),
            models.Index(fields=['tipo', 'fecha'], name='idx_evento_tipo_fecha'),
        ]

    def __str__(self):
        return f"{self.trabajador.nombre_completo} - {self.get_tipo_display()} ({self.fecha})"

    def clean(self):
        """Validaciones específicas por tipo de evento"""
        # Validaciones existentes
        if self.tipo == 'ascenso_permanente' and not self.nuevo_cargo:
            raise ValidationError("Los ascensos requieren especificar el nuevo cargo")

        if self.tipo == 'cambio_regimen' and not self.nuevo_regimen:
            raise ValidationError("Los cambios de régimen requieren especificar el nuevo régimen")

        if self.tipo in ['jornadas_extra', 'doble_turno'] and not self.cantidad_jornadas:
            raise ValidationError("Jornadas extra y dobles turnos requieren especificar la cantidad")

        if self.tipo == 'doble_turno':
            if not self.justificacion:
                raise ValidationError("Los dobles turnos requieren justificación obligatoria")
            if self.cantidad_jornadas and self.cantidad_jornadas > 1:
                raise ValidationError("Los dobles turnos no pueden exceder 1 jornada por día")

        if self.tipo == 'modificacion_subida' and not self.nueva_fecha_subida:
            raise ValidationError("La modificación de subida requiere especificar la nueva fecha de subida")

        # Validación de rango para modificacion_subida
        if self.tipo == 'modificacion_subida' and self.nueva_fecha_subida:
            from datetime import timedelta

            # Validar que esté dentro del rango permitido
            ultimo_registro = self.trabajador.registros_trabajo.filter(
                ciclo_completado=True
            ).order_by('-fecha_retorno').first()

            if ultimo_registro:
                fecha_retorno = ultimo_registro.fecha_retorno
                fecha_minima = fecha_retorno - timedelta(days=10)

                if self.nueva_fecha_subida < fecha_minima:
                    raise ValidationError(
                        f"La nueva fecha de subida no puede ser más de 10 días antes "
                        f"de la fecha de retorno teórica ({fecha_retorno.strftime('%d/%m/%Y')}). "
                        f"Fecha mínima permitida: {fecha_minima.strftime('%d/%m/%Y')}"
                    )

        if self.tipo == 'bono_temporal' and not self.monto_ajuste:
            raise ValidationError("Los bonos requieren especificar el monto")

        # Validación mejorada para descuentos (XOR - uno u otro, no ambos)
        if self.tipo == 'descuento':
            tiene_monto = self.monto_ajuste is not None and self.monto_ajuste > 0
            tiene_jornadas = self.cantidad_jornadas is not None and self.cantidad_jornadas > 0

            if not tiene_monto and not tiene_jornadas:
                raise ValidationError("Los descuentos requieren especificar el monto O la cantidad de jornadas")

            if tiene_monto and tiene_jornadas:
                raise ValidationError("Los descuentos solo pueden tener monto directo O cantidad de jornadas, no ambos")

        if self.tipo == 'venta_descanso' and not self.regenera_ciclo:
            raise ValidationError("La venta de descanso debe especificar si regenera el ciclo")

        # Validaciones adicionales robustas
        if self.tipo == 'jornadas_extra' and (not self.cantidad_jornadas or self.cantidad_jornadas <= 0):
            raise ValidationError("Las jornadas extra deben ser mayor a 0")

    def save(self, *args, **kwargs):
        """Aplicar efectos del evento al guardar"""
        super().save(*args, **kwargs)

        # Aplicar efectos específicos por tipo de evento
        self.aplicar_efectos_evento()

    def delete(self, *args, **kwargs):
        """Revertir efectos del evento al eliminar"""
        # Guardar información antes de eliminar
        tipo_evento = self.tipo
        trabajador = self.trabajador
        fecha_evento = self.fecha

        # Eliminar el evento
        super().delete(*args, **kwargs)

        # Revertir efectos específicos según tipo de evento
        if tipo_evento == 'cambio_regimen':
            # Buscar el régimen anterior (del RegistroTrabajo más reciente anterior a este evento)
            registro_anterior = trabajador.registros_trabajo.filter(
                fecha_bajada__lt=fecha_evento
            ).order_by('-fecha_bajada').first()

            if registro_anterior:
                # Restaurar régimen anterior
                trabajador.regimen_actual = registro_anterior.regimen
                trabajador.save(update_fields=['regimen_actual'])

                # Restaurar fecha_retorno original del último registro
                # Calcular fecha_retorno basada en el régimen anterior
                from datetime import timedelta
                fecha_fin_descanso_original = registro_anterior.fecha_bajada + timedelta(days=registro_anterior.regimen.dias_descanso)
                fecha_retorno_original = fecha_fin_descanso_original + timedelta(days=1)

                # Actualizar el registro con la fecha original
                registro_anterior.fecha_retorno = fecha_retorno_original
                registro_anterior.save(update_fields=['fecha_retorno'])

                # También actualizar fecha_ultima_subida del trabajador
                trabajador.fecha_ultima_subida = fecha_retorno_original
                trabajador.save(update_fields=['fecha_ultima_subida'])

        elif tipo_evento == 'ascenso_permanente':
            # Buscar el cargo anterior (del último periodo antes de este evento)
            # Podríamos implementar un HistorialCargo similar a HistorialSueldo
            # Por ahora, no revertimos automáticamente (requiere intervención manual)
            pass

    def aplicar_efectos_evento(self):
        """Aplicar efectos específicos según el tipo de evento"""

        if self.tipo == 'modificacion_subida' and self.nueva_fecha_subida:
            # Actualizar fecha_ultima_subida del trabajador
            self.trabajador.fecha_ultima_subida = self.nueva_fecha_subida
            self.trabajador.save(update_fields=['fecha_ultima_subida'])

        elif self.tipo == 'ascenso_permanente' and self.nuevo_cargo:
            # Cambiar cargo del trabajador permanentemente
            # NO modificar registros de trabajo existentes (son históricos)
            self.trabajador.cargo_actual = self.nuevo_cargo
            self.trabajador.save(update_fields=['cargo_actual'])

        elif self.tipo == 'cambio_regimen' and self.nuevo_regimen:
            # Cambiar régimen del trabajador permanentemente
            # NO modificar registros de trabajo existentes (son históricos)
            # Los nuevos periodos pagados usarán el nuevo régimen
            self.trabajador.regimen_actual = self.nuevo_regimen
            self.trabajador.save(update_fields=['regimen_actual'])

            # Si se especifica nueva_fecha_subida, actualizar fecha_ultima_subida y fecha_retorno del último registro
            if self.nueva_fecha_subida:
                # Actualizar fecha_ultima_subida del trabajador
                self.trabajador.fecha_ultima_subida = self.nueva_fecha_subida
                self.trabajador.save(update_fields=['fecha_ultima_subida'])

                # Actualizar fecha_retorno del último RegistroTrabajo (si existe)
                ultimo_registro = self.trabajador.registros_trabajo.order_by('-fecha_bajada').first()
                if ultimo_registro:
                    ultimo_registro.fecha_retorno = self.nueva_fecha_subida
                    ultimo_registro.save(update_fields=['fecha_retorno'])

        elif self.tipo == 'venta_descanso' and self.regenera_ciclo:
            # Para venta de descanso, regenerar ciclo
            # El trabajador no baja a descansar, regenera ciclo
            # Esto se manejará en el cálculo de fechas del período
            pass

        # Si el evento está relacionado con un período pagado, recalcular su estado
        if self.periodo_relacionado:
            # Actualizar días efectivos en RegistroTrabajo si existe
            if hasattr(self.periodo_relacionado, 'registro_trabajo'):
                registro = self.periodo_relacionado.registro_trabajo
                registro.dias_trabajados_efectivos = self.periodo_relacionado.dias_trabajados_efectivos
                registro.save(update_fields=['dias_trabajados_efectivos'])

            self.periodo_relacionado.save()  # Dispara marcar_ciclo_completado()

    def calcular_impacto_monetario(self, sueldo_vigente):
        """
        Calcular el impacto monetario de este evento.

        Para 'regada_adicional':
        Fórmula: (Sueldo / Días trabajo del régimen) / 2 * Cantidad de ciclos
        """
        if self.tipo == 'bono_temporal':
            return self.monto_ajuste or 0

        elif self.tipo == 'descuento':
            # Descuento puede ser por monto directo o por jornadas
            if self.monto_ajuste:
                return -self.monto_ajuste  # Descuento directo
            elif self.cantidad_jornadas:
                jornada_diaria = sueldo_vigente / 30  # Base estándar 30 días
                return -(jornada_diaria * self.cantidad_jornadas)  # Descuento por jornadas
            return 0

        elif self.tipo == 'jornadas_extra':
            jornada_diaria = sueldo_vigente / 30  # Base estándar 30 días
            return jornada_diaria * (self.cantidad_jornadas or 0)

        elif self.tipo == 'regada_adicional':
            # Fórmula especial para regadas adicionales:
            # (Sueldo / Días trabajo) / 2 * Cantidad de ciclos
            from decimal import Decimal

            regimen = self.trabajador.regimen_actual
            dias_trabajo_regimen = regimen.dias_trabajo

            # Monto por ciclo/regada = (Sueldo / Días trabajo) / 2
            monto_por_ciclo = (Decimal(str(sueldo_vigente)) / Decimal(str(dias_trabajo_regimen))) / Decimal('2')

            # Total = Monto por ciclo * Cantidad de ciclos (puede ser decimal)
            return monto_por_ciclo * Decimal(str(self.cantidad_jornadas or 0))

        return 0

    def afecta_duracion_ciclo(self):
        """Determina si este evento afecta la duración del ciclo de trabajo"""
        return self.tipo in ['jornadas_extra', 'venta_descanso']

    def calcular_dias_adicionales(self):
        """Calcular días adicionales que agrega este evento al ciclo"""
        if self.tipo == 'jornadas_extra':
            return int(self.cantidad_jornadas or 0)
        elif self.tipo == 'venta_descanso':
            # Venta de descanso extiende el ciclo en los días de descanso
            return self.trabajador.regimen_actual.dias_descanso
        return 0


class PeriodoPagado(models.Model):
    """
    Periodo de trabajo pagado - representa un ciclo laboral completo.
    Puede tener múltiples pagos individuales asociados.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='periodos_pagados')

    TIPOS_PAGO = [
        ('CICLO_COMPLETO', 'Ciclo Completo'),
        ('RETIRO_INCOMPLETO', 'Retiro Incompleto'),
        ('RETIRO_COMPLETO', 'Retiro Completo'),
        ('ADELANTO', 'Adelanto'),
    ]

    trabajador = models.ForeignKey(Trabajador, on_delete=models.CASCADE, related_name='periodos_pagados')
    tipo_pago = models.CharField(max_length=20, choices=TIPOS_PAGO)

    # Régimen aplicado en este periodo (snapshot histórico)
    regimen_aplicado = models.ForeignKey(
        RegimenLaboral,
        on_delete=models.PROTECT,
        related_name='periodos_con_este_regimen',
        null=True,  # Temporalmente nullable para migración
        help_text="Régimen laboral que estaba vigente cuando se creó este periodo"
    )

    # Periodo del trabajo realizado
    fecha_inicio_trabajo = models.DateField(
        help_text="Fecha de inicio del trabajo (primer día laborado)",
        default=date.today
    )
    fecha_fin_trabajo = models.DateField(
        help_text="Fecha de fin del trabajo (último día laborado)",
        default=date.today
    )

    observaciones = models.TextField(blank=True)

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='periodos_creados')

    class Meta:
        verbose_name = "Periodo Pagado"
        verbose_name_plural = "Periodos Pagados"
        ordering = ['empresa', '-fecha_inicio_trabajo', '-created_at']
        indexes = [
            models.Index(fields=['trabajador', '-fecha_inicio_trabajo'], name='idx_periodo_trabajador_fecha'),
            models.Index(fields=['trabajador', 'fecha_inicio_trabajo', 'fecha_fin_trabajo'], name='idx_periodo_solapamiento'),
        ]

    def __str__(self):
        return f"{self.trabajador.nombre_completo} - {self.fecha_inicio_trabajo} a {self.fecha_fin_trabajo}"

    def clean(self):
        """Validaciones robustas del periodo"""
        # Validación básica de fechas
        if self.fecha_fin_trabajo <= self.fecha_inicio_trabajo:
            raise ValidationError("La fecha fin debe ser posterior a la fecha inicio")

        # Validar que trabajador esté ACTIVO al crear período
        if not self.pk and self.trabajador_id:  # Solo al crear (no al editar)
            if self.trabajador.estado_laboral != 'ACTIVO':
                raise ValidationError(f"No se puede crear un período para el trabajador {self.trabajador.nombre_completo} porque no está ACTIVO (estado: {self.trabajador.get_estado_laboral_display()})")

        # Validar que no haya períodos solapados para el mismo trabajador
        if self.trabajador_id:
            periodos_solapados = PeriodoPagado.objects.filter(
                trabajador=self.trabajador
            ).exclude(pk=self.pk).filter(
                # Verificar solapamiento: período nuevo empieza antes de que termine otro
                # O período nuevo termina después de que empiece otro
                models.Q(
                    fecha_inicio_trabajo__lte=self.fecha_fin_trabajo,
                    fecha_fin_trabajo__gte=self.fecha_inicio_trabajo
                )
            )

            if periodos_solapados.exists():
                periodo_conflictivo = periodos_solapados.first()
                raise ValidationError(
                    f"El período ({self.fecha_inicio_trabajo} - {self.fecha_fin_trabajo}) se solapa con "
                    f"período existente: {periodo_conflictivo.fecha_inicio_trabajo} - {periodo_conflictivo.fecha_fin_trabajo}"
                )

        # Validar días trabajados efectivos
        if hasattr(self, 'pk') and self.pk:  # Solo si ya existe
            if self.dias_trabajados_efectivos < 0:
                raise ValidationError("Los días trabajados efectivos no pueden ser negativos")

            if self.dias_trabajados_efectivos > self.dias_trabajados_total:
                raise ValidationError(f"Los días trabajados efectivos ({self.dias_trabajados_efectivos}) no pueden ser mayores a los días trabajados totales ({self.dias_trabajados_total})")

    # Propiedades calculadas dinámicamente
    @property
    def cargo_aplicado(self):
        """Cargo del trabajador en este periodo"""
        return self.trabajador.cargo_actual

    @property
    def sueldo_vigente_aplicado(self):
        """Sueldo vigente aplicado en este periodo"""
        return HistorialSueldo.obtener_sueldo_vigente(self.trabajador.cargo_actual, self.fecha_fin_trabajo)

    @property
    def dias_trabajados_total(self):
        """Total de días trabajados en el periodo (las fechas YA incluyen extensiones)"""
        # Los días trabajados son simplemente el rango de fechas configurado
        # Las extensiones por eventos ya están reflejadas en fecha_fin_trabajo
        return (self.fecha_fin_trabajo - self.fecha_inicio_trabajo).days + 1

    @property
    def dias_trabajados_efectivos(self):
        """Días realmente trabajados considerando descuentos por jornadas"""
        from decimal import Decimal

        dias_base = self.dias_trabajados_total

        # Restar descuentos por jornadas (usar Decimal para mantener precisión)
        descuentos_jornadas = Decimal('0')
        for evento in self.eventos_del_periodo.filter(tipo='descuento'):
            if evento.cantidad_jornadas and not evento.monto_ajuste:
                # Solo contar descuentos por jornadas (no por monto)
                descuentos_jornadas += evento.cantidad_jornadas

        # Convertir dias_base a Decimal para la resta
        return Decimal(str(dias_base)) - descuentos_jornadas

    @property
    def dias_base_regimen(self):
        """Días base según régimen aplicado en este periodo (snapshot histórico)"""
        # Fallback temporal para migración: usar trabajador.regimen_actual si no hay regimen_aplicado
        regimen = self.regimen_aplicado or self.trabajador.regimen_actual
        return regimen.dias_trabajo

    @property
    def dias_extendidos_por_eventos(self):
        """Días adicionales por eventos que extienden el ciclo"""
        dias_adicionales = 0
        for evento in self.eventos_del_periodo.all():
            if evento.afecta_duracion_ciclo():
                dias_adicionales += evento.calcular_dias_adicionales()
        return dias_adicionales

    @property
    def validacion_dias_trabajados(self):
        """Validación: días base + extensiones debe coincidir con período configurado"""
        dias_esperados = self.dias_base_regimen + self.dias_extendidos_por_eventos
        dias_configurados = self.dias_trabajados_total

        return {
            'dias_base_regimen': self.dias_base_regimen,
            'dias_extendidos_eventos': self.dias_extendidos_por_eventos,
            'dias_esperados': dias_esperados,
            'dias_configurados': dias_configurados,
            'coincide': dias_esperados == dias_configurados,
            'diferencia': dias_configurados - dias_esperados
        }

    @property
    def dias_descanso(self):
        """Días de descanso según régimen aplicado en este periodo (snapshot histórico)"""
        # Fallback temporal para migración: usar trabajador.regimen_actual si no hay regimen_aplicado
        regimen = self.regimen_aplicado or self.trabajador.regimen_actual
        return regimen.dias_descanso

    @property
    def dias_totales_pagados(self):
        """Total de días pagados (trabajados + descanso)"""
        return self.dias_trabajados_total + self.dias_descanso

    @property
    def eventos_del_periodo(self):
        """Eventos laborales aplicados en este periodo"""
        return self.trabajador.eventos_laborales.filter(
            fecha__gte=self.fecha_inicio_trabajo,
            fecha__lte=self.fecha_fin_trabajo,
            periodo_relacionado=self
        )

    @property
    def monto_base(self):
        """
        Monto base calculado automáticamente.

        El sueldo se calcula por: días trabajados efectivos + días de descanso.
        Se ajusta proporcionalmente según los días realmente trabajados.

        Ejemplos:
        - Régimen 24x6, trabajó 19 días → se paga 19 + 6 = 25 días
        - Régimen 24x6, trabajó 24 días → se paga sueldo completo (24 + 6 = 30 días)
        - Régimen 24x6, trabajó 36 días → se paga 36 + 6 = 42 días (más del sueldo base)

        Jornada diaria = sueldo / 30
        Total = jornada_diaria * (días_efectivos + días_descanso)
        """
        from decimal import Decimal

        sueldo_completo = self.sueldo_vigente_aplicado
        dias_regimen_trabajo = Decimal(str(self.dias_base_regimen))  # Convertir a Decimal
        # Fallback temporal para migración
        regimen = self.regimen_aplicado or self.trabajador.regimen_actual
        dias_regimen_descanso = regimen.dias_descanso  # Usar régimen aplicado (snapshot)
        dias_efectivos = self.dias_trabajados_efectivos  # Ya es Decimal

        # Calcular jornada diaria (sueldo / 30 días) - convertir a Decimal
        jornada_diaria = Decimal(str(sueldo_completo)) / Decimal('30')

        # Si trabajó menos días que el régimen, calcular proporcionalmente
        if dias_efectivos < dias_regimen_trabajo:
            # Pagar por: días efectivos trabajados + días de descanso
            dias_totales_a_pagar = dias_efectivos + Decimal(str(dias_regimen_descanso))
            return jornada_diaria * dias_totales_a_pagar

        # Si trabajó MÁS días que el régimen, también calcular proporcionalmente
        if dias_efectivos > dias_regimen_trabajo:
            # Pagar por: días efectivos trabajados + días de descanso
            dias_totales_a_pagar = dias_efectivos + Decimal(str(dias_regimen_descanso))
            return jornada_diaria * dias_totales_a_pagar

        # Si trabajó exactamente los días del régimen, pagar sueldo completo
        return Decimal(str(sueldo_completo))

    @property
    def monto_jornadas_extra(self):
        """Monto por jornadas extra calculado desde eventos"""
        total = 0
        for evento in self.eventos_del_periodo.filter(tipo='jornadas_extra'):
            total += evento.calcular_impacto_monetario(self.sueldo_vigente_aplicado)
        return total

    @property
    def monto_regadas_adicionales(self):
        """Monto por regadas adicionales (ciclos extras) calculado desde eventos"""
        total = 0
        for evento in self.eventos_del_periodo.filter(tipo='regada_adicional'):
            total += evento.calcular_impacto_monetario(self.sueldo_vigente_aplicado)
        return total

    @property
    def monto_bonos(self):
        """Monto de bonos calculado desde eventos"""
        total = 0
        for evento in self.eventos_del_periodo.filter(tipo='bono_temporal'):
            total += evento.calcular_impacto_monetario(self.sueldo_vigente_aplicado)
        return total

    @property
    def monto_descuentos(self):
        """
        Monto de descuentos calculado desde eventos (positivo para restar).

        IMPORTANTE: Solo considera descuentos por monto_ajuste (descuentos directos).
        Los descuentos por cantidad_jornadas ya están aplicados en monto_base
        a través de dias_trabajados_efectivos.
        """
        total = 0
        for evento in self.eventos_del_periodo.filter(tipo='descuento'):
            # SOLO contar descuentos directos (monto_ajuste)
            # Los descuentos por jornadas ya están en dias_trabajados_efectivos
            if evento.monto_ajuste:
                total += abs(evento.monto_ajuste)
        return total

    @property
    def porcentaje_aplicado(self):
        """Porcentaje aplicado según tipo de retiro"""
        if self.tipo_pago == 'RETIRO_INCOMPLETO' and self.dias_trabajados_total <= 7:
            return 50.00
        return 100.00

    @property
    def monto_total_a_pagar(self):
        """Monto total que se debe pagar por este periodo"""
        base = self.monto_base
        if self.porcentaje_aplicado < 100:
            base = base * (self.porcentaje_aplicado / 100)

        total = (
            base +
            self.monto_jornadas_extra +
            self.monto_regadas_adicionales +
            self.monto_bonos -
            self.monto_descuentos
        )
        return total

    @property
    def monto_pagado(self):
        """Total de pagos realizados para este periodo"""
        return self.pagos_individuales.aggregate(
            total=models.Sum('monto')
        )['total'] or 0

    @property
    def saldo_pendiente(self):
        """Saldo pendiente de pago"""
        return self.monto_total_a_pagar - self.monto_pagado

    @property
    def esta_completamente_pagado(self):
        """Indica si el periodo está completamente pagado"""
        return self.saldo_pendiente <= 0

    def marcar_ciclo_completado(self):
        """
        Marca el ciclo como completado cuando todos los pagos están realizados
        y actualiza la fecha_ultima_subida del trabajador
        """
        # Verificar que esté completamente pagado
        if not self.esta_completamente_pagado:
            return

        # Obtener el registro de trabajo asociado
        try:
            registro = self.registro_trabajo
        except RegistroTrabajo.DoesNotExist:
            # Si no existe registro de trabajo, no hacer nada
            return

        # Solo proceder si el ciclo no está ya marcado como completado
        if not registro.ciclo_completado:
            # Marcar ciclo como completado
            registro.ciclo_completado = True
            registro.save(update_fields=['ciclo_completado'])

            # Actualizar fecha_ultima_subida para preparar próximo ciclo
            if registro.fecha_retorno:
                self.trabajador.fecha_ultima_subida = registro.fecha_retorno
                self.trabajador.save(update_fields=['fecha_ultima_subida'])


    def actualizar_fecha_ultima_subida(self):
        """
        DEPRECATED: Se mantiene por compatibilidad, usar marcar_ciclo_completado()
        """
        pass  # Ya no se usa en el flujo normal

    def save(self, *args, **kwargs):
        """
        Guardar periodo pagado y crear/actualizar automáticamente RegistroTrabajo.
        Según documentación, todo PeriodoPagado debe generar un RegistroTrabajo.
        """
        is_new = not self.pk
        skip_ciclo_check = kwargs.pop('skip_ciclo_check', False)

        # CRÍTICO: Si es nuevo, asignar régimen_aplicado desde trabajador.regimen_actual
        # Esto crea un snapshot histórico que no cambiará si el trabajador cambia de régimen
        if is_new and not self.regimen_aplicado_id:
            self.regimen_aplicado = self.trabajador.regimen_actual

        super().save(*args, **kwargs)

        from datetime import timedelta

        # Calcular fechas del ciclo completo según régimen
        fecha_inicio_descanso = self.fecha_fin_trabajo + timedelta(days=1)
        fecha_fin_descanso = fecha_inicio_descanso + timedelta(days=self.dias_descanso - 1)
        fecha_retorno = fecha_fin_descanso + timedelta(days=1)

        if is_new:
            # Verificar si ya existe un RegistroTrabajo (podría haber sido creado por el signal)
            try:
                registro_existente = self.registro_trabajo
                # Si ya existe, actualizarlo con las fechas correctas
                registro_existente.fecha_subida = self.fecha_inicio_trabajo
                registro_existente.fecha_bajada = self.fecha_fin_trabajo
                registro_existente.fecha_inicio_descanso = fecha_inicio_descanso
                registro_existente.fecha_fin_descanso = fecha_fin_descanso
                registro_existente.fecha_retorno = fecha_retorno
                registro_existente.dias_trabajados_efectivos = self.dias_trabajados_efectivos
                registro_existente.save(update_fields=[
                    'fecha_subida', 'fecha_bajada', 'fecha_inicio_descanso',
                    'fecha_fin_descanso', 'fecha_retorno', 'dias_trabajados_efectivos'
                ])
            except RegistroTrabajo.DoesNotExist:
                # Solo crear si NO existe
                RegistroTrabajo.objects.create(
                    empresa=self.empresa,  # CRÍTICO: Asignar empresa_id
                    trabajador=self.trabajador,
                    regimen=self.trabajador.regimen_actual,
                    periodo_pagado=self,
                    fecha_subida=self.fecha_inicio_trabajo,
                    fecha_bajada=self.fecha_fin_trabajo,
                    fecha_inicio_descanso=fecha_inicio_descanso,
                    fecha_fin_descanso=fecha_fin_descanso,
                    fecha_retorno=fecha_retorno,
                    dias_trabajados_efectivos=self.dias_trabajados_efectivos,
                    ciclo_completado=False,  # Se marca True cuando se completan los pagos
                    created_by=getattr(self, '_created_by', None)  # Se asignará desde admin
                )

            # CRÍTICO: Actualizar fecha_ultima_subida del trabajador con fecha_inicio_trabajo
            # Esto asegura que el dashboard calcule correctamente desde el inicio real del período
            self.trabajador.fecha_ultima_subida = self.fecha_inicio_trabajo
            self.trabajador.save(update_fields=['fecha_ultima_subida'])
        else:
            # Si es una edición, actualizar el RegistroTrabajo asociado
            try:
                registro = self.registro_trabajo
                registro.fecha_subida = self.fecha_inicio_trabajo
                registro.fecha_bajada = self.fecha_fin_trabajo
                registro.fecha_inicio_descanso = fecha_inicio_descanso
                registro.fecha_fin_descanso = fecha_fin_descanso
                registro.fecha_retorno = fecha_retorno
                registro.dias_trabajados_efectivos = self.dias_trabajados_efectivos
                registro.save(update_fields=[
                    'fecha_subida', 'fecha_bajada', 'fecha_inicio_descanso',
                    'fecha_fin_descanso', 'fecha_retorno', 'dias_trabajados_efectivos'
                ])
            except RegistroTrabajo.DoesNotExist:
                # Si por alguna razón no existe, crearlo (caso excepcional)
                RegistroTrabajo.objects.create(
                    empresa=self.empresa,
                    trabajador=self.trabajador,
                    regimen=self.trabajador.regimen_actual,
                    periodo_pagado=self,
                    fecha_subida=self.fecha_inicio_trabajo,
                    fecha_bajada=self.fecha_fin_trabajo,
                    fecha_inicio_descanso=fecha_inicio_descanso,
                    fecha_fin_descanso=fecha_fin_descanso,
                    fecha_retorno=fecha_retorno,
                    dias_trabajados_efectivos=self.dias_trabajados_efectivos,
                    ciclo_completado=False,
                    created_by=getattr(self, '_created_by', None)
                )

        # SIEMPRE verificar si debe marcarse como completado (en cada save)
        # Esto cubre ediciones de pagos, múltiples saves, etc.
        if not skip_ciclo_check:
            self.marcar_ciclo_completado()


class Pago(models.Model):
    """
    Pago individual realizado para un periodo pagado específico.
    Puede haber múltiples pagos por periodo (diferentes vouchers, fechas, montos).
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='pagos')

    periodo_pagado = models.ForeignKey(
        PeriodoPagado,
        on_delete=models.CASCADE,
        related_name='pagos_individuales',
        help_text="Periodo pagado al que pertenece este pago"
    )

    fecha_pago = models.DateField(help_text="Fecha en que se realizó este pago individual")
    monto = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Monto de este pago individual"
    )

    # Voucher de pago (archivo protegido) - NO obligatorio
    voucher = models.FileField(
        upload_to='vouchers/%Y/%m/',
        blank=True,
        null=True,
        help_text="Voucher de pago (opcional)"
    )

    descripcion = models.CharField(
        max_length=200,
        blank=True,
        help_text="Descripción del pago (ej: Adelanto, Pago parcial, Pago final)"
    )

    observaciones = models.TextField(blank=True)

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='pagos_individuales_creados')

    class Meta:
        verbose_name = "Pago Individual"
        verbose_name_plural = "Pagos Individuales"
        ordering = ['empresa', '-fecha_pago', '-created_at']

    def __str__(self):
        return f"{self.periodo_pagado.trabajador.nombre_completo} - S/{self.monto} ({self.fecha_pago})"

    def clean(self):
        """Validaciones del pago"""
        if self.monto <= 0:
            raise ValidationError("El monto debe ser mayor a cero")

        # NOTA: Se removió la validación de sobrepagos para permitir pagos que excedan
        # el monto total cuando el usuario lo considere necesario (ej: al agregar eventos
        # laborales posteriormente, bonos adicionales, etc.)

    @property
    def trabajador(self):
        """Trabajador del periodo pagado"""
        return self.periodo_pagado.trabajador

    def save(self, *args, **kwargs):
        """
        Al guardar un pago (crear o editar), verificar si el periodo está
        completamente pagado y marcar el ciclo como completado si es necesario
        """
        super().save(*args, **kwargs)

        # Actualizar el estado del periodo asociado
        # Esto funciona tanto para pagos nuevos como editados
        self.periodo_pagado.save()  # Dispara marcar_ciclo_completado()

    def delete(self, *args, **kwargs):
        """
        Al eliminar un pago, actualizar el estado del periodo
        """
        periodo = self.periodo_pagado
        super().delete(*args, **kwargs)

        # Actualizar el estado del periodo después de eliminar el pago
        periodo.save()  # Dispara marcar_ciclo_completado()


class RegistroTrabajo(models.Model):
    """
    Registro formal de trabajo que se crea SOLO al procesar pagos.
    Contiene las fechas reales (no proyectadas) del ciclo laboral.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='registros_trabajo')

    trabajador = models.ForeignKey(Trabajador, on_delete=models.CASCADE, related_name='registros_trabajo')
    regimen = models.ForeignKey(RegimenLaboral, on_delete=models.PROTECT)
    periodo_pagado = models.OneToOneField(
        PeriodoPagado,
        on_delete=models.CASCADE,
        related_name='registro_trabajo',
        help_text="Periodo pagado asociado a este registro (relación 1:1)"
    )

    # Fechas reales del ciclo (definitivas)
    fecha_subida = models.DateField(help_text="Fecha real de inicio del ciclo")
    fecha_bajada = models.DateField(help_text="Fecha real de finalización del trabajo")
    fecha_inicio_descanso = models.DateField(null=True, blank=True)
    fecha_fin_descanso = models.DateField(null=True, blank=True)
    fecha_retorno = models.DateField(null=True, blank=True)

    # Métricas del ciclo (solo datos únicos, no redundantes)
    dias_trabajados_efectivos = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        help_text="Días realmente trabajados (snapshot histórico real, puede incluir fracciones)"
    )
    ciclo_completado = models.BooleanField(
        default=False,
        help_text="True cuando todos los pagos del periodo han sido completados"
    )

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='registros_creados')

    class Meta:
        verbose_name = "Registro de Trabajo"
        verbose_name_plural = "Registros de Trabajo"
        ordering = ['empresa', '-fecha_subida']

    def __str__(self):
        return f"{self.trabajador.nombre_completo} - {self.regimen.nombre} ({self.fecha_subida})"

    @property
    def duracion_ciclo_dias(self):
        """Duración total del ciclo en días"""
        return (self.fecha_bajada - self.fecha_subida).days + 1

    @property
    def dias_jornadas_extra(self):
        """Obtiene jornadas extra del periodo asociado (dinámico)"""
        if not hasattr(self, '_jornadas_extra_cached'):
            jornadas_extra = self.periodo_pagado.eventos.filter(
                tipo='jornadas_extra'
            ).aggregate(total=models.Sum('cantidad_jornadas'))['total'] or 0
            self._jornadas_extra_cached = jornadas_extra
        return self._jornadas_extra_cached

    @property
    def cantidad_regadas_adicionales(self):
        """Obtiene regadas adicionales (ciclos extras) del periodo asociado (dinámico)"""
        if not hasattr(self, '_regadas_adicionales_cached'):
            regadas = self.periodo_pagado.eventos_del_periodo.filter(
                tipo='regada_adicional'
            ).aggregate(total=models.Sum('cantidad_jornadas'))['total'] or 0
            self._regadas_adicionales_cached = regadas
        return self._regadas_adicionales_cached

    def save(self, *args, **kwargs):
        """RegistroTrabajo se crea automáticamente, no requiere lógica especial de save"""
        super().save(*args, **kwargs)


# Función global para obtener sueldo vigente (acceso directo)
def obtener_sueldo_vigente(cargo, fecha_pago):
    """
    Función global que encapsula la función del modelo HistorialSueldo.
    Esta función debe usarse en todos los cálculos de pagos.
    """
    return HistorialSueldo.obtener_sueldo_vigente(cargo, fecha_pago)
