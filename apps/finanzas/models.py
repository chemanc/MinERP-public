"""
Modelos para el módulo de Finanzas de MinERP

Este módulo implementa la gestión financiera completa incluyendo:
- Sistema de participaciones (registrales y no registrales)
- Control de cuentas financieras con saldos dinámicos
- Análisis costo-beneficio de ventas de mineral
- Estados dinámicos de socios con automatización
- Integración con módulo Personal para control de nómina
"""

from decimal import Decimal
from datetime import date, timedelta
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.conf import settings


class ConfiguracionEmpresa(models.Model):
    """
    Configuración general de la empresa minera.
    Solo debe existir un registro de este modelo por empresa.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='configuraciones_empresa')

    nombre_empresa = models.CharField(max_length=200, default="Demo Mining Corp S.A.C.")

    # Configuraciones financieras
    monto_multa_fijo = models.DecimalField(
        max_digits=10, decimal_places=2, default=50.00,
        help_text="Monto fijo de multa por cuota vencida"
    )
    plazo_pago_cuotas_dias = models.PositiveIntegerField(
        default=3,
        help_text="Días de plazo para pagar cuotas"
    )

    # Configuraciones de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='configuraciones_creadas')

    class Meta:
        verbose_name = "Configuración de Empresa"
        verbose_name_plural = "Configuración de Empresa"
        constraints = [
            models.UniqueConstraint(fields=['empresa'], name='unique_configuracion_por_empresa')
        ]

    def __str__(self):
        return f"Configuración: {self.nombre_empresa}"

    def save(self, *args, **kwargs):
        """Solo permitir un registro de configuración por empresa"""
        if not self.pk and ConfiguracionEmpresa.objects.filter(empresa=self.empresa).exists():
            raise ValidationError("Solo puede existir una configuración por empresa")
        return super().save(*args, **kwargs)

    @classmethod
    def get_configuracion(cls):
        """Obtiene la configuración actual o crea una por defecto"""
        config = cls.objects.first()
        if not config:
            # Si no hay configuración, crear una por defecto
            config = cls.objects.create(
                created_by_id=1  # Usuario admin por defecto
            )
        return config


class Socio(models.Model):
    """
    Socio de la empresa minera con estados dinámicos y participaciones.
    El estado se actualiza automáticamente según el pago de cuotas.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='socios')

    ESTADOS_SOCIO = [
        ('PENDIENTE_CUOTA_INGRESO', 'Pendiente Cuota de Ingreso'),
        ('ACTIVO', 'Activo'),
        ('MOROSO', 'Moroso'),
        ('SUSPENDIDO', 'Suspendido'),
        ('INACTIVO', 'Inactivo'),
    ]

    # Datos personales
    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)
    dni = models.CharField(max_length=8)
    telefono = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    fecha_ingreso = models.DateField(
        help_text="Fecha de ingreso como socio"
    )

    # Estado del socio (calculado automáticamente)
    estado_socio = models.CharField(
        max_length=30,
        choices=ESTADOS_SOCIO,
        default='PENDIENTE_CUOTA_INGRESO',
        help_text="Estado calculado automáticamente según cuotas"
    )
    activo = models.BooleanField(default=True)

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='socios_creados')

    class Meta:
        verbose_name = "Socio"
        verbose_name_plural = "Socios"
        ordering = ['empresa', 'apellidos', 'nombres']
        indexes = [
            models.Index(fields=['empresa', 'estado_socio', 'activo'], name='idx_socio_empresa_estado'),
            models.Index(fields=['empresa', 'dni'], name='idx_socio_empresa_dni'),
            models.Index(fields=['empresa', 'fecha_ingreso'], name='idx_socio_empresa_fecha'),
        ]
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'dni'], name='unique_socio_dni_por_empresa')
        ]

    def __str__(self):
        return f"{self.apellidos}, {self.nombres} ({self.dni})"

    @property
    def nombre_completo(self):
        """Nombre completo del socio"""
        return f"{self.nombres} {self.apellidos}"

    @property
    def cuota_ingreso_completada(self):
        """
        Verifica si el socio completó su cuota de ingreso.
        Se calcula dinámicamente revisando pagos de cuotas de ingreso.
        """
        from .models import Cuota, PagoSocio

        cuotas_ingreso = Cuota.objects.filter(
            tipo_cuota='CUOTA_INGRESO',
            participantes=self,
            activa=True
        )

        for cuota in cuotas_ingreso:
            pagos_realizados = PagoSocio.objects.filter(
                socio=self,
                cuota=cuota
            ).aggregate(total=models.Sum('monto_pagado'))['total'] or 0

            if pagos_realizados < cuota.valor_cuota:
                return False

        return cuotas_ingreso.exists()  # True si hay cuotas y están pagadas

    @property
    def al_dia_con_cuotas(self):
        """
        Verifica si el socio está al día con todas sus cuotas (sin multas pendientes).
        Se calcula dinámicamente.
        """
        from .models import Cuota, PagoSocio, MultaSocio

        # Verificar cuotas pendientes
        cuotas_activas = Cuota.objects.filter(
            participantes=self,
            activa=True
        )

        for cuota in cuotas_activas:
            pagos_realizados = PagoSocio.objects.filter(
                socio=self,
                cuota=cuota
            ).aggregate(total=models.Sum('monto_pagado'))['total'] or 0

            if pagos_realizados < cuota.valor_cuota:
                return False

        # Verificar multas pendientes
        multas_pendientes = MultaSocio.objects.filter(
            socio=self,
            pagada=False
        ).exists()

        return not multas_pendientes

    @property
    def porcentaje_participacion_total(self):
        """
        Calcula el porcentaje total de participación del socio.
        Suma participaciones registrales + no registrales.
        El porcentaje se calcula sobre el total real de acciones de todos los socios.
        """
        # Participaciones de este socio
        participacion_registral = self.participaciones_registrales.filter(
            activa=True
        ).aggregate(total=models.Sum('cantidad_acciones'))['total'] or 0

        participacion_no_registral = self.participaciones_no_registrales.filter(
            activa=True
        ).aggregate(total=models.Sum('cantidad_acciones'))['total'] or 0

        # Total de acciones de este socio
        total_participacion_socio = participacion_registral + participacion_no_registral

        # Total de acciones de TODOS los socios (registrales)
        total_acciones_registrales = ParticipacionRegistral.objects.filter(
            activa=True
        ).aggregate(total=models.Sum('cantidad_acciones'))['total'] or 0

        # Total de acciones de TODOS los socios (no registrales)
        total_acciones_no_registrales = ParticipacionNoRegistral.objects.filter(
            activa=True
        ).aggregate(total=models.Sum('cantidad_acciones'))['total'] or 0

        # Total de acciones de la empresa
        total_acciones_empresa = total_acciones_registrales + total_acciones_no_registrales

        return (total_participacion_socio / total_acciones_empresa) * 100 if total_acciones_empresa > 0 else 0

    @classmethod
    def get_total_acciones_empresa(cls):
        """Obtiene el total de acciones de todos los socios"""
        total_registrales = ParticipacionRegistral.objects.filter(
            activa=True
        ).aggregate(total=models.Sum('cantidad_acciones'))['total'] or 0

        total_no_registrales = ParticipacionNoRegistral.objects.filter(
            activa=True
        ).aggregate(total=models.Sum('cantidad_acciones'))['total'] or 0

        return total_registrales + total_no_registrales

    @classmethod
    def get_estadisticas_participacion(cls):
        """Obtiene estadísticas completas de participación"""
        socios_activos = cls.objects.filter(activo=True)
        total_acciones = cls.get_total_acciones_empresa()

        return {
            'total_socios': socios_activos.count(),
            'total_acciones': total_acciones,
            'participacion_promedio': (100 / socios_activos.count()) if socios_activos.count() > 0 else 0,
            'acciones_registrales': ParticipacionRegistral.objects.filter(
                activa=True
            ).aggregate(total=models.Sum('cantidad_acciones'))['total'] or 0,
            'acciones_no_registrales': ParticipacionNoRegistral.objects.filter(
                activa=True
            ).aggregate(total=models.Sum('cantidad_acciones'))['total'] or 0,
        }

    def clean(self):
        """Validaciones del socio"""
        if self.fecha_ingreso > date.today():
            raise ValidationError("La fecha de ingreso no puede ser futura")

    def actualizar_estado_automatico(self):
        """
        Actualiza automáticamente el estado del socio según sus cuotas.
        Llamado por signals cuando cambian los pagos.
        """
        if not self.cuota_ingreso_completada:
            self.estado_socio = 'PENDIENTE_CUOTA_INGRESO'
        elif self.al_dia_con_cuotas:
            self.estado_socio = 'ACTIVO'
        else:
            # Verificar si hay multas vencidas (moroso) o demasiadas multas (suspendido)
            from .models import MultaSocio
            multas_pendientes = MultaSocio.objects.filter(socio=self, pagada=False).count()

            if multas_pendientes >= 3:  # Configurable en settings
                self.estado_socio = 'SUSPENDIDO'
            else:
                self.estado_socio = 'MOROSO'


class ParticipacionRegistral(models.Model):
    """
    Participaciones inscritas en Registros Públicos.
    Un socio puede tener múltiples registros registrales históricos.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='participaciones_registrales')

    socio = models.ForeignKey(
        Socio,
        on_delete=models.CASCADE,
        related_name='participaciones_registrales'
    )
    cantidad_acciones = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Cantidad de acciones registrales"
    )
    fecha_inscripcion = models.DateField(
        help_text="Fecha de inscripción en Registros Públicos"
    )
    numero_partida_registral = models.CharField(
        max_length=50,
        help_text="Número de partida registral"
    )
    activa = models.BooleanField(
        default=True,
        help_text="Si esta participación está activa"
    )

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='participaciones_registrales_creadas')

    class Meta:
        verbose_name = "Participación Registral"
        verbose_name_plural = "Participaciones Registrales"
        ordering = ['empresa', '-fecha_inscripcion']
        indexes = [
            models.Index(fields=['empresa', 'socio', 'activa'], name='idx_part_reg_empresa_socio'),
        ]
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'numero_partida_registral', 'socio'], name='unique_part_reg_por_empresa')
        ]

    def __str__(self):
        return f"{self.socio.nombre_completo} - {self.cantidad_acciones} acciones ({self.numero_partida_registral})"

    def clean(self):
        """Validaciones de participación registral"""
        if self.cantidad_acciones <= 0:
            raise ValidationError("La cantidad de acciones debe ser mayor a cero")

        if self.fecha_inscripcion > date.today():
            raise ValidationError("La fecha de inscripción no puede ser futura")


class Equipo(models.Model):
    """
    Maquinarias y equipos que generan participaciones no registrales.
    Permite múltiples propietarios con distribución de acciones.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='equipos')

    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True)
    fecha_adquisicion = models.DateField(
        help_text="Fecha de adquisición del equipo"
    )
    valor_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Valor total del equipo"
    )
    acciones_no_registrales_totales = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Total de acciones no registrales que genera este equipo"
    )
    activo = models.BooleanField(default=True)

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='equipos_creados')

    class Meta:
        verbose_name = "Equipo"
        verbose_name_plural = "Equipos"
        ordering = ['empresa', 'nombre']
        indexes = [
            models.Index(fields=['empresa', 'activo'], name='idx_equipo_empresa_activo'),
            models.Index(fields=['empresa', 'fecha_adquisicion'], name='idx_equipo_empresa_fecha'),
        ]
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'nombre'], name='unique_equipo_nombre_por_empresa')
        ]

    def __str__(self):
        return f"{self.nombre} - {self.acciones_no_registrales_totales} acciones"

    @property
    def acciones_asignadas(self):
        """Total de acciones ya asignadas a socios"""
        return self.participaciones_no_registrales.filter(
            activa=True
        ).aggregate(total=models.Sum('cantidad_acciones'))['total'] or 0

    @property
    def acciones_disponibles(self):
        """Acciones disponibles para asignar"""
        if not self.pk or not self.acciones_no_registrales_totales:
            return self.acciones_no_registrales_totales or 0
        acciones_asignadas = self.acciones_asignadas or 0
        return self.acciones_no_registrales_totales - acciones_asignadas

    @property
    def porcentaje_asignado(self):
        """Porcentaje de acciones ya asignadas"""
        if not self.pk or not self.acciones_no_registrales_totales:
            return 0
        if self.acciones_no_registrales_totales > 0:
            acciones_asignadas = self.acciones_asignadas or 0
            return (acciones_asignadas / self.acciones_no_registrales_totales) * 100
        return 0

    def clean(self):
        """Validaciones del equipo"""
        if self.valor_total <= 0:
            raise ValidationError("El valor total debe ser mayor a cero")

        if self.acciones_no_registrales_totales <= 0:
            raise ValidationError("Las acciones totales deben ser mayor a cero")

        if self.fecha_adquisicion > date.today():
            raise ValidationError("La fecha de adquisición no puede ser futura")


class ParticipacionNoRegistral(models.Model):
    """
    Participaciones por aportes de maquinaria.
    Un equipo puede tener múltiples socios, un socio múltiples equipos.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='participaciones_no_registrales')

    socio = models.ForeignKey(
        Socio,
        on_delete=models.CASCADE,
        related_name='participaciones_no_registrales'
    )
    equipo = models.ForeignKey(
        Equipo,
        on_delete=models.CASCADE,
        related_name='participaciones_no_registrales'
    )
    cantidad_acciones = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Cantidad de acciones no registrales"
    )
    fecha_asignacion = models.DateField(
        help_text="Fecha de asignación de la participación"
    )
    motivo_asignacion = models.CharField(
        max_length=200,
        help_text="Motivo de la asignación (ej: Aporte de maquinaria)"
    )
    activa = models.BooleanField(
        default=True,
        help_text="Si esta participación está activa"
    )

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='participaciones_no_registrales_creadas')

    class Meta:
        verbose_name = "Participación No Registral"
        verbose_name_plural = "Participaciones No Registrales"
        ordering = ['empresa', '-fecha_asignacion']
        indexes = [
            models.Index(fields=['empresa', 'socio', 'activa'], name='idx_part_noreg_empresa_socio'),
            models.Index(fields=['empresa', 'equipo', 'activa'], name='idx_part_noreg_empresa_equipo'),
        ]
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'socio', 'equipo', 'fecha_asignacion'], name='unique_part_noreg_por_empresa')
        ]

    def __str__(self):
        return f"{self.socio.nombre_completo} - {self.cantidad_acciones} acciones ({self.equipo.nombre})"

    def clean(self):
        """Validaciones de participación no registral"""
        if self.cantidad_acciones <= 0:
            raise ValidationError("La cantidad de acciones debe ser mayor a cero")

        if self.fecha_asignacion > date.today():
            raise ValidationError("La fecha de asignación no puede ser futura")

        # Validar que no se exceda el total de acciones del equipo
        if self.equipo_id:
            otras_participaciones = ParticipacionNoRegistral.objects.filter(
                equipo=self.equipo,
                activa=True
            ).exclude(pk=self.pk).aggregate(total=models.Sum('cantidad_acciones'))['total'] or 0

            total_con_esta = otras_participaciones + self.cantidad_acciones

            if total_con_esta > self.equipo.acciones_no_registrales_totales:
                raise ValidationError(
                    f"Las acciones asignadas ({total_con_esta}) exceden el total disponible "
                    f"del equipo ({self.equipo.acciones_no_registrales_totales})"
                )


class CuentaFinanciera(models.Model):
    """
    Sistema de cuentas separadas para control de flujo financiero.
    Saldo calculado dinámicamente: sum(ingresos) - sum(egresos).
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='cuentas_financieras')

    TIPOS_CUENTA = [
        ('CAJA_PERSONAL', 'Caja Personal'),
        ('CAJA_GASTOS_OPERATIVOS', 'Caja Gastos Operativos'),
        ('CUENTA_GENERAL', 'Cuenta General'),
        ('CUENTA_ESPECIAL', 'Cuenta Especial'),
    ]

    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True)
    tipo_cuenta = models.CharField(
        max_length=30,
        choices=TIPOS_CUENTA,
        help_text="Tipo de cuenta para control de flujo"
    )
    activa = models.BooleanField(default=True)

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='cuentas_financieras_creadas')

    class Meta:
        verbose_name = "Cuenta Financiera"
        verbose_name_plural = "Cuentas Financieras"
        ordering = ['empresa', 'tipo_cuenta', 'nombre']
        indexes = [
            models.Index(fields=['empresa', 'tipo_cuenta', 'activa'], name='idx_cuenta_empresa_tipo'),
        ]
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'nombre'], name='unique_cuenta_nombre_por_empresa')
        ]

    def __str__(self):
        return f"{self.nombre} ({self.get_tipo_cuenta_display()})"

    @property
    def saldo_actual(self):
        """
        Saldo actual calculado dinámicamente.
        sum(ingresos) - sum(egresos) de esta cuenta.
        """
        from decimal import Decimal

        total_ingresos = self.ingresos.aggregate(
            total=models.Sum('monto_bruto')
        )['total'] or Decimal('0')

        total_egresos = self.egresos.aggregate(
            total=models.Sum('monto')
        )['total'] or Decimal('0')

        return Decimal(str(total_ingresos)) - Decimal(str(total_egresos))

    @property
    def tiene_saldo_suficiente(self):
        """Indica si la cuenta tiene saldo positivo"""
        return self.saldo_actual > 0

    def validar_saldo_para_egreso(self, monto_egreso):
        """
        Valida si hay saldo suficiente para un egreso.
        Retorna True si es válido, False si no.
        """
        from decimal import Decimal
        return self.saldo_actual >= Decimal(str(monto_egreso))

    def clean(self):
        """Validaciones de cuenta financiera"""
        if not self.nombre.strip():
            raise ValidationError("El nombre de la cuenta es obligatorio")


class TipoIngreso(models.Model):
    """
    Categorías específicas de ingresos con lógica empresarial.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='tipos_ingreso')
    TIPOS_PRINCIPALES = [
        ('cuota_ingreso', 'Cuota de Ingreso'),
        ('cuota_impuesta', 'Cuota Impuesta'),
        ('venta_mineral', 'Venta de Mineral'),
        ('aporte_extraordinario', 'Aporte Extraordinario'),
        ('otros', 'Otros Ingresos'),
    ]

    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True)
    tipo_principal = models.CharField(
        max_length=30,
        choices=TIPOS_PRINCIPALES,
        help_text="Tipo principal para lógica empresarial"
    )
    requiere_detalle_venta = models.BooleanField(
        default=False,
        help_text="Si requiere detalle de venta de mineral"
    )
    activo = models.BooleanField(default=True)

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='tipos_ingreso_creados')

    class Meta:
        verbose_name = "Tipo de Ingreso"
        verbose_name_plural = "Tipos de Ingreso"
        ordering = ['empresa', 'nombre']
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'nombre'], name='unique_tipo_ingreso_por_empresa')
        ]

    def __str__(self):
        return self.nombre

    def clean(self):
        """Validaciones del tipo de ingreso"""
        if self.tipo_principal == 'venta_mineral' and not self.requiere_detalle_venta:
            self.requiere_detalle_venta = True


class DetalleVenta(models.Model):
    """
    Sistema específico para ventas de mineral con análisis costo-beneficio.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='detalles_venta')
    TIPOS_PROCESAMIENTO = [
        ('EN_BRUTO', 'En Bruto'),
        ('PROCESADO', 'Procesado'),
    ]

    tipo_procesamiento = models.CharField(
        max_length=15,
        choices=TIPOS_PROCESAMIENTO,
        help_text="Tipo de procesamiento del mineral"
    )
    lugar_venta = models.CharField(
        max_length=200,
        help_text="Lugar donde se realizó la venta"
    )
    fecha_venta = models.DateField(
        help_text="Fecha de la venta"
    )
    responsables_venta = models.ManyToManyField(
        Socio,
        related_name='ventas_responsables',
        help_text="Socios responsables de la venta"
    )
    monto_venta_bruto = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Monto bruto de la venta"
    )

    # Costos intrínsecos (campos separados para análisis)
    costo_flete = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(Decimal('0'))],
        help_text="Costo de flete"
    )
    costo_procesamiento = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(Decimal('0'))],
        help_text="Costo de procesamiento"
    )
    costo_insumos = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(Decimal('0'))],
        help_text="Costo de insumos"
    )

    observaciones = models.TextField(blank=True)

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='detalles_venta_creados')

    class Meta:
        verbose_name = "Detalle de Venta"
        verbose_name_plural = "Detalles de Venta"
        ordering = ['empresa', '-fecha_venta']
        indexes = [
            models.Index(fields=['empresa', 'fecha_venta'], name='idx_detventa_emp_fecha'),
            models.Index(fields=['empresa', 'tipo_procesamiento'], name='idx_detventa_emp_tipo'),
        ]

    def __str__(self):
        return f"Venta {self.tipo_procesamiento} - S/{self.monto_venta_bruto} ({self.fecha_venta})"

    @property
    def costos_intrínsecos_total(self):
        """Total de costos intrínsecos"""
        flete = self.costo_flete or 0
        procesamiento = self.costo_procesamiento or 0
        insumos = self.costo_insumos or 0
        return flete + procesamiento + insumos

    @property
    def beneficio_neto(self):
        """Beneficio neto calculado: monto_bruto - costos_intrínsecos"""
        monto_bruto = self.monto_venta_bruto or 0
        return monto_bruto - self.costos_intrínsecos_total

    @property
    def margen_porcentual(self):
        """Margen de beneficio en porcentaje"""
        if self.monto_venta_bruto and self.monto_venta_bruto > 0:
            return (self.beneficio_neto / self.monto_venta_bruto) * 100
        return 0

    @property
    def rentabilidad_categoria(self):
        """Categoriza la rentabilidad de la venta"""
        margen = self.margen_porcentual
        if margen >= 30:
            return "EXCELENTE"
        elif margen >= 20:
            return "BUENA"
        elif margen >= 10:
            return "REGULAR"
        elif margen >= 0:
            return "BAJA"
        else:
            return "PÉRDIDA"

    def clean(self):
        """Validaciones del detalle de venta"""
        if self.monto_venta_bruto <= 0:
            raise ValidationError("El monto de venta debe ser mayor a cero")

        if self.fecha_venta > date.today():
            raise ValidationError("La fecha de venta no puede ser futura")

        # Validar que los costos no excedan el monto bruto
        if self.costos_intrínsecos_total > self.monto_venta_bruto:
            raise ValidationError("Los costos intrínsecos no pueden exceder el monto bruto de la venta")


class Ingreso(models.Model):
    """
    Registro de todos los ingresos económicos con control de cuentas.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='ingresos')

    tipo_ingreso = models.ForeignKey(
        TipoIngreso,
        on_delete=models.PROTECT,
        related_name='ingresos'
    )
    fecha = models.DateField(help_text="Fecha del ingreso")
    monto_bruto = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Monto bruto del ingreso"
    )
    descripcion = models.CharField(
        max_length=200,
        help_text="Descripción del ingreso"
    )
    documento_respaldo = models.CharField(
        max_length=100,
        blank=True,
        help_text="Número de documento de respaldo"
    )

    # Relaciones financieras
    cuenta_destino = models.ForeignKey(
        CuentaFinanciera,
        on_delete=models.PROTECT,
        related_name='ingresos',
        help_text="Cuenta donde se deposita el ingreso"
    )

    # Relaciones opcionales para trazabilidad
    cuota_relacionada = models.ForeignKey(
        'Cuota',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ingresos_generados',
        help_text="Cuota que generó este ingreso (opcional)"
    )
    venta_relacionada = models.ForeignKey(
        DetalleVenta,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ingresos_generados',
        help_text="Venta que generó este ingreso (opcional)"
    )

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='ingresos_creados')

    class Meta:
        verbose_name = "Ingreso"
        verbose_name_plural = "Ingresos"
        ordering = ['empresa', '-fecha', '-created_at']
        indexes = [
            models.Index(fields=['empresa', 'fecha', 'cuenta_destino'], name='idx_ingreso_empresa_fecha_cta'),
            models.Index(fields=['empresa', 'tipo_ingreso', '-fecha'], name='idx_ingreso_empresa_tipo_fecha'),
        ]

    def __str__(self):
        return f"{self.tipo_ingreso.nombre} - S/{self.monto_bruto} ({self.fecha})"

    def clean(self):
        """Validaciones del ingreso"""
        if self.monto_bruto <= 0:
            raise ValidationError("El monto del ingreso debe ser mayor a cero")

        if self.fecha > date.today():
            raise ValidationError("La fecha del ingreso no puede ser futura")


class TipoEgreso(models.Model):
    """
    Categorías de gastos organizados por cuenta con control de autorización.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='tipos_egreso')

    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True)
    cuenta_predeterminada = models.ForeignKey(
        CuentaFinanciera,
        on_delete=models.PROTECT,
        related_name='tipos_egreso_predeterminados',
        help_text="Cuenta predeterminada para este tipo de egreso"
    )
    requiere_autorizacion = models.BooleanField(
        default=False,
        help_text="Si requiere autorización especial"
    )
    activo = models.BooleanField(default=True)

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='tipos_egreso_creados')

    class Meta:
        verbose_name = "Tipo de Egreso"
        verbose_name_plural = "Tipos de Egreso"
        ordering = ['empresa', 'nombre']
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'nombre'], name='unique_tipo_egreso_por_empresa')
        ]

    def __str__(self):
        return self.nombre


class Egreso(models.Model):
    """
    Registro de todas las salidas económicas con control de cuentas y autorización.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='egresos')

    tipo_egreso = models.ForeignKey(
        TipoEgreso,
        on_delete=models.PROTECT,
        related_name='egresos'
    )
    fecha = models.DateField(help_text="Fecha del egreso")
    monto = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Monto del egreso"
    )
    descripcion = models.CharField(
        max_length=200,
        help_text="Descripción del egreso"
    )
    # Sistema de documentación tributaria expandido
    TIPOS_DOCUMENTO = [
        ('SIN_DOCUMENTO', 'Sin Documento'),
        ('NOTA_VENTA', 'Nota de Venta'),
        ('BOLETA', 'Boleta'),
        ('FACTURA', 'Factura'),
    ]

    tipo_documento = models.CharField(
        max_length=20,
        choices=TIPOS_DOCUMENTO,
        default='SIN_DOCUMENTO',
        help_text="Tipo de documento de respaldo"
    )
    documento_respaldo = models.CharField(
        max_length=100,
        blank=True,
        help_text="Número de documento de respaldo"
    )
    es_documento_tributario = models.BooleanField(
        default=False,
        help_text="Marcar si el documento es tributario (contabilizable)"
    )
    archivo_documento = models.ImageField(
        upload_to='egresos/documentos/%Y/%m/',
        blank=True,
        null=True,
        help_text="Foto del documento (opcional)"
    )

    # Control financiero
    cuenta_origen = models.ForeignKey(
        CuentaFinanciera,
        on_delete=models.PROTECT,
        related_name='egresos',
        help_text="Cuenta de donde sale el dinero"
    )
    proveedor = models.ForeignKey(
        'Proveedor',
        on_delete=models.PROTECT,
        related_name='egresos_proveedor',
        null=True,
        blank=True,
        help_text="Proveedor del cual se realizó la compra"
    )

    # Control de autorización
    autorizado_por = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='egresos_autorizados',
        help_text="Usuario que autoriza el egreso"
    )

    # Integración con Personal (opcional)
    periodo_personal_relacionado = models.ForeignKey(
        'personal.PeriodoPagado',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='egresos_generados',
        help_text="Período de nómina que generó este egreso (opcional)"
    )

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='egresos_creados')

    class Meta:
        verbose_name = "Egreso"
        verbose_name_plural = "Egresos"
        ordering = ['empresa', '-fecha', '-created_at']
        indexes = [
            models.Index(fields=['empresa', 'fecha', 'cuenta_origen'], name='idx_egreso_empresa_fecha_cta'),
            models.Index(fields=['empresa', 'tipo_egreso', '-fecha'], name='idx_egreso_empresa_tipo_fecha'),
        ]

    def __str__(self):
        return f"{self.tipo_egreso.nombre} - S/{self.monto} ({self.fecha})"

    @property
    def total_productos(self):
        """Subtotal de todos los productos en este egreso"""
        return self.productos_comprados.aggregate(
            total=models.Sum(models.F('cantidad') * models.F('precio_unitario'))
        )['total'] or Decimal('0')

    @property
    def tiene_sobreprecios(self):
        """Indica si hay productos con sobreprecio en este egreso"""
        return self.productos_comprados.filter(es_sobreprecio=True).exists()

    @property
    def cantidad_productos(self):
        """Cantidad de productos diferentes en este egreso"""
        return self.productos_comprados.count()

    def clean(self):
        """Validaciones del egreso"""
        if self.monto <= 0:
            raise ValidationError("El monto del egreso debe ser mayor a cero")

        if self.fecha > date.today():
            raise ValidationError("La fecha del egreso no puede ser futura")

        # Validar documentación según tipo
        if self.tipo_documento != 'SIN_DOCUMENTO' and not self.documento_respaldo.strip():
            raise ValidationError("Debe especificar el número del documento")

        # Auto-marcar como tributario si es factura
        if self.tipo_documento == 'FACTURA':
            self.es_documento_tributario = True

        # Validar saldo suficiente en cuenta origen
        if self.cuenta_origen_id:
            if not self.cuenta_origen.validar_saldo_para_egreso(self.monto):
                raise ValidationError(
                    f"Saldo insuficiente en {self.cuenta_origen.nombre}. "
                    f"Saldo actual: S/{self.cuenta_origen.saldo_actual:.2f}, "
                    f"Egreso solicitado: S/{self.monto:.2f}"
                )

    def save(self, *args, **kwargs):
        """Lógica adicional al guardar egreso"""
        # Auto-marcar como tributario si es factura
        if self.tipo_documento == 'FACTURA':
            self.es_documento_tributario = True

        super().save(*args, **kwargs)


class Cuota(models.Model):
    """
    Cuota establecida por gerencia con lógica específica para diferentes tipos.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='cuotas')

    TIPOS_CUOTA = [
        ('CUOTA_INGRESO', 'Cuota de Ingreso'),
        ('CUOTA_IMPUESTA', 'Cuota Impuesta'),
    ]

    ESTADOS_CUOTA = [
        ('VIGENTE', 'Vigente'),
        ('VENCIDA', 'Vencida'),
        ('COMPLETADA', 'Completada'),
    ]

    tipo_cuota = models.CharField(
        max_length=20,
        choices=TIPOS_CUOTA,
        help_text="Tipo específico de cuota"
    )
    fecha_establecimiento = models.DateField(
        help_text="Fecha cuando se estableció la cuota"
    )
    fecha_vencimiento = models.DateField(
        help_text="Fecha límite para pago"
    )
    valor_cuota = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Valor de la cuota"
    )
    descripcion = models.TextField(
        help_text="Descripción de la cuota"
    )
    activa = models.BooleanField(default=True)

    # Participantes (M2M)
    participantes = models.ManyToManyField(
        Socio,
        related_name='cuotas_asignadas',
        help_text="Socios que deben pagar esta cuota"
    )

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='cuotas_creadas')

    class Meta:
        verbose_name = "Cuota"
        verbose_name_plural = "Cuotas"
        ordering = ['empresa', '-fecha_establecimiento']
        indexes = [
            models.Index(fields=['empresa', 'tipo_cuota', 'activa'], name='idx_cuota_empresa_tipo_activa'),
            models.Index(fields=['empresa', 'fecha_vencimiento'], name='idx_cuota_empresa_vencimiento'),
        ]

    def __str__(self):
        return f"{self.get_tipo_cuota_display()} - S/{self.valor_cuota} (vence: {self.fecha_vencimiento})"

    @property
    def estado_calculado(self):
        """Estado calculado según fecha actual y pagos"""
        hoy = date.today()

        # Verificar si está completada (todos los participantes pagaron)
        if self.esta_completamente_pagada:
            return 'COMPLETADA'

        # Verificar si está vencida
        if hoy > self.fecha_vencimiento:
            return 'VENCIDA'

        # Si no está vencida ni completada, está vigente
        return 'VIGENTE'

    @property
    def esta_completamente_pagada(self):
        """Verifica si todos los participantes pagaron completamente"""
        for socio in self.participantes.all():
            pagos_socio = self.pagos_socios.filter(socio=socio).aggregate(
                total=models.Sum('monto_pagado')
            )['total'] or 0

            if pagos_socio < self.valor_cuota:
                return False

        return True

    @property
    def plazo_dias_restantes(self):
        """Días restantes para vencimiento (negativo si ya venció)"""
        if not self.fecha_vencimiento:
            return 0
        return (self.fecha_vencimiento - date.today()).days

    def clean(self):
        """Validaciones de cuota"""
        if self.fecha_vencimiento <= self.fecha_establecimiento:
            raise ValidationError("La fecha de vencimiento debe ser posterior a la fecha de establecimiento")

        if self.valor_cuota <= 0:
            raise ValidationError("El valor de la cuota debe ser mayor a cero")

        # Validar plazo mínimo (configurable)
        plazo_minimo = 3  # días
        if (self.fecha_vencimiento - self.fecha_establecimiento).days < plazo_minimo:
            raise ValidationError(f"El plazo mínimo para pago es {plazo_minimo} días")


class PagoSocio(models.Model):
    """
    Registro de pagos de cuotas por socio individual.
    Permite sobrepago voluntario sin beneficio adicional.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='pagos_socios')

    socio = models.ForeignKey(
        Socio,
        on_delete=models.CASCADE,
        related_name='pagos_cuotas'
    )
    cuota = models.ForeignKey(
        Cuota,
        on_delete=models.CASCADE,
        related_name='pagos_socios'
    )
    fecha_pago = models.DateField(help_text="Fecha del pago")
    monto_pagado = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Monto pagado (permite sobrepago)"
    )
    voucher_pago = models.FileField(
        upload_to='vouchers_socios/%Y/%m/',
        blank=True,
        null=True,
        help_text="Voucher del pago (opcional)"
    )
    cuenta_destino = models.ForeignKey(
        CuentaFinanciera,
        on_delete=models.PROTECT,
        related_name='pagos_socios_recibidos',
        help_text="Cuenta donde se depositó el pago"
    )
    observaciones = models.TextField(blank=True)

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='pagos_socios_creados')

    class Meta:
        verbose_name = "Pago de Socio"
        verbose_name_plural = "Pagos de Socios"
        ordering = ['empresa', '-fecha_pago', '-created_at']
        indexes = [
            models.Index(fields=['empresa', 'socio', '-fecha_pago'], name='idx_pago_empresa_socio_fecha'),
            models.Index(fields=['empresa', 'cuota', 'socio'], name='idx_pago_empresa_cuota_socio'),
        ]

    def __str__(self):
        return f"{self.socio.nombre_completo} - S/{self.monto_pagado} ({self.cuota.get_tipo_cuota_display()})"

    @property
    def es_sobrepago(self):
        """Indica si el pago excede el valor de la cuota"""
        if not self.monto_pagado or not self.cuota or not self.cuota.valor_cuota:
            return False
        return self.monto_pagado > self.cuota.valor_cuota

    @property
    def excedente_pago(self):
        """Monto de excedente si es sobrepago"""
        if self.es_sobrepago:
            return self.monto_pagado - self.cuota.valor_cuota
        return 0

    def clean(self):
        """Validaciones del pago de socio"""
        if self.monto_pagado <= 0:
            raise ValidationError("El monto pagado debe ser mayor a cero")

        if self.fecha_pago > date.today():
            raise ValidationError("La fecha de pago no puede ser futura")

        # Validar que el socio esté asignado a la cuota
        if self.cuota_id and self.socio_id:
            if not self.cuota.participantes.filter(pk=self.socio.pk).exists():
                raise ValidationError(f"El socio {self.socio.nombre_completo} no está asignado a esta cuota")


class MultaSocio(models.Model):
    """
    Multas automáticas por pago tardío de cuotas.
    Se generan automáticamente al día siguiente del vencimiento.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='multas_socios')

    socio = models.ForeignKey(
        Socio,
        on_delete=models.CASCADE,
        related_name='multas'
    )
    cuota = models.ForeignKey(
        Cuota,
        on_delete=models.CASCADE,
        related_name='multas_generadas'
    )
    fecha_aplicacion = models.DateField(
        help_text="Fecha cuando se aplicó la multa"
    )
    monto_multa = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Monto fijo de la multa"
    )

    # Control de pago de multa
    pagada = models.BooleanField(default=False)
    fecha_pago_multa = models.DateField(
        null=True,
        blank=True,
        help_text="Fecha cuando se pagó la multa"
    )
    cuenta_destino = models.ForeignKey(
        CuentaFinanciera,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='multas_pagadas',
        help_text="Cuenta donde se pagó la multa"
    )

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='multas_creadas')

    class Meta:
        verbose_name = "Multa de Socio"
        verbose_name_plural = "Multas de Socios"
        ordering = ['empresa', '-fecha_aplicacion']
        indexes = [
            models.Index(fields=['empresa', 'socio', 'pagada'], name='idx_multa_empresa_socio_pagada'),
            models.Index(fields=['empresa', 'fecha_aplicacion'], name='idx_multa_empresa_fecha'),
        ]
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'socio', 'cuota'], name='unique_multa_socio_cuota_por_empresa')
        ]

    def __str__(self):
        estado = "Pagada" if self.pagada else "Pendiente"
        return f"Multa {self.socio.nombre_completo} - S/{self.monto_multa} ({estado})"

    def clean(self):
        """Validaciones de multa"""
        if self.monto_multa <= 0:
            raise ValidationError("El monto de la multa debe ser mayor a cero")

        if self.pagada and not self.fecha_pago_multa:
            raise ValidationError("Si la multa está pagada, debe especificar la fecha de pago")

        if self.fecha_pago_multa and not self.pagada:
            raise ValidationError("Si hay fecha de pago, la multa debe estar marcada como pagada")


# ========== SISTEMA EXPANDIDO DE EGRESOS ==========

class Proveedor(models.Model):
    """
    Base de datos de proveedores para control de precios y comparaciones.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='proveedores')

    # Información básica
    nombre = models.CharField(max_length=150, unique=True)
    ruc = models.CharField(
        max_length=11,
        blank=True,
        help_text="RUC del proveedor (si lo tiene)"
    )
    telefono = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    direccion = models.TextField(blank=True)

    # Estado del proveedor
    es_mejor_proveedor = models.BooleanField(
        default=False,
        help_text="Marcar si es uno de los mejores proveedores"
    )
    activo = models.BooleanField(default=True)

    # Notas internas
    observaciones = models.TextField(
        blank=True,
        help_text="Observaciones internas sobre el proveedor"
    )

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='proveedores_creados')

    class Meta:
        verbose_name = "Proveedor"
        verbose_name_plural = "Proveedores"
        ordering = ['empresa', 'nombre']
        indexes = [
            models.Index(fields=['empresa', 'nombre'], name='idx_proveedor_empresa_nombre'),
            models.Index(fields=['empresa', 'es_mejor_proveedor', 'activo'], name='idx_prov_empresa_mejor_activo'),
        ]
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'nombre'], name='unique_proveedor_nombre_por_empresa')
        ]

    def __str__(self):
        marca = "⭐ " if self.es_mejor_proveedor else ""
        return f"{marca}{self.nombre}"

    @property
    def total_compras(self):
        """Total de compras realizadas a este proveedor"""
        return self.egresos_proveedor.aggregate(
            total=models.Sum('monto')
        )['total'] or Decimal('0')

    @property
    def productos_frecuentes(self):
        """Productos que se compran frecuentemente a este proveedor"""
        return ProductoEgreso.objects.filter(
            egreso__proveedor=self
        ).values('producto_tipico__nombre').annotate(
            cantidad_compras=models.Count('id')
        ).order_by('-cantidad_compras')[:5]


class ProductoTipico(models.Model):
    """
    Catálogo indexado de productos típicos para requerimientos y compras.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='productos_tipicos')

    # Información del producto
    nombre = models.CharField(max_length=200, unique=True)
    descripcion = models.TextField(blank=True)
    categoria = models.CharField(
        max_length=100,
        help_text="Categoría del producto (ej: Herramientas, Insumos, Combustible)"
    )
    unidad_medida = models.CharField(
        max_length=50,
        help_text="Unidad de medida (ej: Unidad, Kg, Litros, m²)"
    )

    # Información de costo
    precio_referencial = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Precio referencial promedio"
    )
    precio_maximo = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Precio máximo aceptable"
    )

    # Estado del producto
    activo = models.BooleanField(default=True)
    es_critico = models.BooleanField(
        default=False,
        help_text="Producto crítico para las operaciones"
    )

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='productos_tipicos_creados')

    class Meta:
        verbose_name = "Producto Típico"
        verbose_name_plural = "Productos Típicos"
        ordering = ['empresa', 'categoria', 'nombre']
        indexes = [
            models.Index(fields=['empresa', 'categoria', 'activo'], name='idx_prod_empresa_cat_activo'),
            models.Index(fields=['empresa', 'nombre'], name='idx_prod_empresa_nombre'),
            models.Index(fields=['empresa', 'es_critico'], name='idx_prod_empresa_critico'),
        ]
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'nombre'], name='unique_producto_nombre_por_empresa')
        ]

    def __str__(self):
        critico = "🔴 " if self.es_critico else ""
        return f"{critico}{self.nombre} ({self.unidad_medida})"

    @property
    def precio_promedio_real(self):
        """Precio promedio basado en compras reales"""
        productos_egreso = ProductoEgreso.objects.filter(producto_tipico=self)
        if productos_egreso.exists():
            return productos_egreso.aggregate(
                promedio=models.Avg('precio_unitario')
            )['promedio']
        return self.precio_referencial

    @property
    def ultimo_precio_compra(self):
        """Último precio de compra registrado"""
        ultimo = ProductoEgreso.objects.filter(
            producto_tipico=self
        ).order_by('-egreso__fecha').first()
        return ultimo.precio_unitario if ultimo else None

    @property
    def proveedores_frecuentes(self):
        """Proveedores que más venden este producto"""
        return ProductoEgreso.objects.filter(
            producto_tipico=self
        ).values('egreso__proveedor__nombre').annotate(
            cantidad_compras=models.Count('id')
        ).order_by('-cantidad_compras')[:3]


class ProductoEgreso(models.Model):
    """
    Desglose de productos específicos en cada egreso/compra.
    Permite análisis detallado de costos por producto.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='productos_egresos')

    egreso = models.ForeignKey(
        Egreso,
        on_delete=models.CASCADE,
        related_name='productos_comprados'
    )
    producto_tipico = models.ForeignKey(
        ProductoTipico,
        on_delete=models.PROTECT,
        related_name='compras_realizadas',
        help_text="Producto del catálogo típico"
    )

    # Detalles de la compra
    cantidad = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        validators=[MinValueValidator(Decimal('0.001'))],
        help_text="Cantidad comprada"
    )
    precio_unitario = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Precio por unidad"
    )

    # Análisis de precios
    es_sobreprecio = models.BooleanField(
        default=False,
        help_text="Marcado automáticamente si supera precios anteriores"
    )
    diferencia_precio = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Diferencia con precio referencial (+ o -)"
    )

    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Producto en Egreso"
        verbose_name_plural = "Productos en Egresos"
        ordering = ['empresa', 'egreso', 'producto_tipico']
        indexes = [
            models.Index(fields=['empresa', 'egreso', 'producto_tipico'], name='idx_prodegre_emp_egre_prod'),
            models.Index(fields=['empresa', 'producto_tipico', '-created_at'], name='idx_prodegre_emp_prod_fecha'),
            models.Index(fields=['empresa', 'es_sobreprecio'], name='idx_prodegre_emp_sobreprecio'),
        ]

    def __str__(self):
        return f"{self.producto_tipico.nombre} - {self.cantidad} {self.producto_tipico.unidad_medida}"

    @property
    def subtotal(self):
        """Subtotal de este producto en el egreso"""
        if not self.cantidad or not self.precio_unitario:
            return 0
        return self.cantidad * self.precio_unitario

    def save(self, *args, **kwargs):
        """Análisis automático de precios al guardar"""
        if self.producto_tipico:
            # Calcular diferencia con precio referencial
            if self.producto_tipico.precio_referencial:
                self.diferencia_precio = self.precio_unitario - self.producto_tipico.precio_referencial

                # Marcar como sobreprecio si supera en más del 20%
                umbral_sobreprecio = self.producto_tipico.precio_referencial * Decimal('1.2')
                self.es_sobreprecio = self.precio_unitario > umbral_sobreprecio

            # Calcular diferencia con último precio
            ultimo_producto = ProductoEgreso.objects.filter(
                producto_tipico=self.producto_tipico
            ).exclude(pk=self.pk).order_by('-egreso__fecha').first()

            if ultimo_producto:
                diferencia_ultimo = self.precio_unitario - ultimo_producto.precio_unitario
                # Si no hay precio referencial, usar el 15% del último precio como umbral
                if not self.producto_tipico.precio_referencial:
                    umbral = ultimo_producto.precio_unitario * Decimal('1.15')
                    self.es_sobreprecio = self.precio_unitario > umbral
                    self.diferencia_precio = diferencia_ultimo

        super().save(*args, **kwargs)