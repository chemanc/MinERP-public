"""
Modelos relacionados con Cuadrillas (equipos de trabajo)
"""
from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from apps.operacion_minera.choices import (
    TipoIntegranteCuadrilla,
    MotivoSalidaCuadrilla,
    TurnoTrabajo,
    EstadoCalendarioCuadrilla,
)


class Cuadrilla(models.Model):
    """
    Representa un equipo de trabajo en la mina.

    Composición estándar:
    - 1 Perforista (obligatorio)
    - 1 Ayudante (obligatorio)
    - 2 Peones (obligatorios)

    Total: 4 personas
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='cuadrillas')

    codigo = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='Código',
        help_text='Código único de la cuadrilla (ej: CUAD-001, CUAD-A)'
    )
    nombre = models.CharField(
        max_length=200,
        verbose_name='Nombre',
        help_text='Nombre descriptivo de la cuadrilla'
    )

    # Estado
    activa = models.BooleanField(
        default=True,
        verbose_name='Activa',
        help_text='Indica si la cuadrilla está operativa'
    )
    fecha_formacion = models.DateField(
        verbose_name='Fecha de Formación'
    )
    fecha_disolucion = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Disolución',
        help_text='Fecha en que se disolvió la cuadrilla'
    )
    motivo_disolucion = models.TextField(
        blank=True,
        verbose_name='Motivo de Disolución'
    )

    # Turno actual
    turno_actual = models.CharField(
        max_length=20,
        choices=TurnoTrabajo.choices,
        default=TurnoTrabajo.DIA,
        verbose_name='Turno Actual',
        help_text='Turno en el que trabaja actualmente (rota cada 10 días)'
    )

    # Información adicional
    observaciones = models.TextField(
        blank=True,
        verbose_name='Observaciones'
    )

    # Metadatos
    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )
    ultima_actualizacion = models.DateTimeField(
        auto_now=True,
        verbose_name='Última Actualización'
    )

    class Meta:
        verbose_name = 'Cuadrilla'
        verbose_name_plural = 'Cuadrillas'
        ordering = ['empresa', 'codigo']
        indexes = [
            models.Index(fields=['empresa', 'codigo']),
            models.Index(fields=['empresa', 'activa']),
            models.Index(fields=['empresa', 'turno_actual']),
        ]
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'codigo'], name='unique_cuadrilla_codigo_por_empresa')
        ]

    def __str__(self):
        estado = "Activa" if self.activa else "Inactiva"
        return f"{self.codigo} - {self.nombre} ({estado})"

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Si está disuelta, debe tener fecha y motivo
        if not self.activa and self.fecha_disolucion is None:
            raise ValidationError({
                'fecha_disolucion': 'Una cuadrilla inactiva debe tener fecha de disolución'
            })

        if self.fecha_disolucion and not self.motivo_disolucion:
            raise ValidationError({
                'motivo_disolucion': 'Debe especificar el motivo de disolución'
            })

        # Validar fechas
        if self.fecha_disolucion and self.fecha_formacion:
            if self.fecha_disolucion < self.fecha_formacion:
                raise ValidationError({
                    'fecha_disolucion': 'La fecha de disolución no puede ser anterior a la fecha de formación'
                })

    @property
    def integrantes_actuales(self):
        """Retorna los integrantes vigentes de la cuadrilla"""
        from django.utils import timezone
        hoy = timezone.now().date()

        return self.historial_integrantes.filter(
            fecha_inicio__lte=hoy,
            fecha_fin__isnull=True
        ).select_related('trabajador')

    @property
    def esta_completa(self):
        """
        Verifica si la cuadrilla tiene la composición completa:
        1 perforista, 1 ayudante, 2 peones
        """
        integrantes = self.integrantes_actuales

        tiene_perforista = integrantes.filter(tipo_integrante=TipoIntegranteCuadrilla.PERFORISTA).exists()
        tiene_ayudante = integrantes.filter(tipo_integrante=TipoIntegranteCuadrilla.AYUDANTE).exists()
        cantidad_peones = integrantes.filter(tipo_integrante=TipoIntegranteCuadrilla.PEON).count()

        return tiene_perforista and tiene_ayudante and cantidad_peones == 2

    @property
    def composicion_actual(self):
        """Retorna un diccionario con la composición actual"""
        integrantes = self.integrantes_actuales

        return {
            'perforista': integrantes.filter(tipo_integrante=TipoIntegranteCuadrilla.PERFORISTA).first(),
            'ayudante': integrantes.filter(tipo_integrante=TipoIntegranteCuadrilla.AYUDANTE).first(),
            'peones': list(integrantes.filter(tipo_integrante=TipoIntegranteCuadrilla.PEON)),
            'completa': self.esta_completa,
        }

    @property
    def frente_actual(self):
        """Retorna el frente donde está trabajando actualmente"""
        from django.utils import timezone
        hoy = timezone.now().date()

        calendario = self.calendarios.filter(
            fecha=hoy,
            estado=EstadoCalendarioCuadrilla.TRABAJANDO
        ).select_related('frente_trabajo').first()

        return calendario.frente_trabajo if calendario else None

    @property
    def dias_en_turno_actual(self):
        """Calcula cuántos días lleva en el turno actual"""
        ultimo_cambio = self.historial_turnos.order_by('-fecha_cambio').first()

        if ultimo_cambio:
            from django.utils import timezone
            hoy = timezone.now().date()
            dias = (hoy - ultimo_cambio.fecha_cambio).days
            return dias
        return 0


class HistorialIntegrantesCuadrilla(models.Model):
    """
    Historial de integrantes de una cuadrilla.

    Registra cambios en la composición (entradas, salidas, cambios de rol).
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='historial_integrantes_cuadrilla')

    cuadrilla = models.ForeignKey(
        Cuadrilla,
        on_delete=models.CASCADE,
        related_name='historial_integrantes',
        verbose_name='Cuadrilla'
    )
    trabajador = models.ForeignKey(
        'personal.Trabajador',
        on_delete=models.PROTECT,
        related_name='historial_cuadrillas',
        verbose_name='Trabajador'
    )
    tipo_integrante = models.CharField(
        max_length=20,
        choices=TipoIntegranteCuadrilla.choices,
        verbose_name='Tipo de Integrante',
        help_text='Rol del trabajador en la cuadrilla'
    )

    # Periodo de permanencia
    fecha_inicio = models.DateField(
        verbose_name='Fecha de Inicio',
        help_text='Fecha en que se integró a la cuadrilla'
    )
    fecha_fin = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Fin',
        help_text='Dejar vacío si aún es parte de la cuadrilla'
    )

    motivo_salida = models.CharField(
        max_length=20,
        choices=MotivoSalidaCuadrilla.choices,
        blank=True,
        verbose_name='Motivo de Salida'
    )
    observaciones = models.TextField(
        blank=True,
        verbose_name='Observaciones'
    )

    # Metadatos
    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )

    class Meta:
        verbose_name = 'Historial de Integrante'
        verbose_name_plural = 'Historial de Integrantes'
        ordering = ['empresa', '-fecha_inicio']
        indexes = [
            models.Index(fields=['empresa', 'cuadrilla', 'fecha_fin']),
            models.Index(fields=['empresa', 'trabajador', 'fecha_fin']),
        ]
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'cuadrilla', 'trabajador', 'fecha_inicio'], name='unique_historial_integrante_por_empresa')
        ]

    def __str__(self):
        estado = "Activo" if not self.fecha_fin else f"Hasta {self.fecha_fin}"
        return f"{self.trabajador} - {self.cuadrilla.codigo} ({self.get_tipo_integrante_display()}) - {estado}"

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Validar fechas
        if self.fecha_fin and self.fecha_inicio:
            if self.fecha_fin < self.fecha_inicio:
                raise ValidationError({
                    'fecha_fin': 'La fecha de fin no puede ser anterior a la fecha de inicio'
                })

        # Si tiene fecha fin, debe tener motivo de salida
        if self.fecha_fin and not self.motivo_salida:
            raise ValidationError({
                'motivo_salida': 'Debe especificar el motivo de salida'
            })

        # Validar que no haya duplicados activos
        if not self.fecha_fin and self.cuadrilla_id and self.trabajador_id:
            duplicados = HistorialIntegrantesCuadrilla.objects.filter(
                cuadrilla=self.cuadrilla,
                trabajador=self.trabajador,
                fecha_fin__isnull=True
            ).exclude(pk=self.pk)

            if duplicados.exists():
                raise ValidationError(
                    f'{self.trabajador} ya está activo en esta cuadrilla'
                )

    @property
    def esta_activo(self):
        """Verifica si el integrante está actualmente en la cuadrilla"""
        return self.fecha_fin is None


class HistorialTurnoCuadrilla(models.Model):
    """
    Historial de cambios de turno de una cuadrilla.

    Los turnos rotan cada 10 días: DÍA → NOCHE → DÍA → ...
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='historial_turnos_cuadrilla')

    cuadrilla = models.ForeignKey(
        Cuadrilla,
        on_delete=models.CASCADE,
        related_name='historial_turnos',
        verbose_name='Cuadrilla'
    )
    turno_anterior = models.CharField(
        max_length=20,
        choices=TurnoTrabajo.choices,
        verbose_name='Turno Anterior'
    )
    turno_nuevo = models.CharField(
        max_length=20,
        choices=TurnoTrabajo.choices,
        verbose_name='Turno Nuevo'
    )
    fecha_cambio = models.DateField(
        verbose_name='Fecha de Cambio',
        help_text='Fecha en que inició el nuevo turno'
    )

    observaciones = models.TextField(
        blank=True,
        verbose_name='Observaciones'
    )

    # Metadatos
    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )

    class Meta:
        verbose_name = 'Historial de Turno'
        verbose_name_plural = 'Historial de Turnos'
        ordering = ['empresa', '-fecha_cambio']
        indexes = [
            models.Index(fields=['empresa', 'cuadrilla', 'fecha_cambio']),
        ]

    def __str__(self):
        return f"{self.cuadrilla.codigo} - {self.get_turno_anterior_display()} → {self.get_turno_nuevo_display()} ({self.fecha_cambio})"

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # No puede cambiar al mismo turno
        if self.turno_anterior == self.turno_nuevo:
            raise ValidationError(
                'El turno nuevo debe ser diferente al turno anterior'
            )


class CalendarioCuadrilla(models.Model):
    """
    Calendario de asignación diaria de cuadrillas a frentes.

    Registra qué cuadrilla trabajó en qué frente cada día.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='calendarios_cuadrilla')

    cuadrilla = models.ForeignKey(
        Cuadrilla,
        on_delete=models.CASCADE,
        related_name='calendarios',
        verbose_name='Cuadrilla'
    )
    frente_trabajo = models.ForeignKey(
        'operacion_minera.FrenteTrabajo',
        on_delete=models.PROTECT,
        related_name='calendarios',
        verbose_name='Frente de Trabajo'
    )

    fecha = models.DateField(
        verbose_name='Fecha'
    )
    turno = models.CharField(
        max_length=20,
        choices=TurnoTrabajo.choices,
        verbose_name='Turno',
        help_text='Turno en el que trabajó ese día'
    )

    estado = models.CharField(
        max_length=20,
        choices=EstadoCalendarioCuadrilla.choices,
        default=EstadoCalendarioCuadrilla.TRABAJANDO,
        verbose_name='Estado'
    )

    observaciones = models.TextField(
        blank=True,
        verbose_name='Observaciones',
        help_text='Incidencias, ausencias, etc.'
    )

    # Metadatos
    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )
    ultima_actualizacion = models.DateTimeField(
        auto_now=True,
        verbose_name='Última Actualización'
    )

    class Meta:
        verbose_name = 'Calendario de Cuadrilla'
        verbose_name_plural = 'Calendarios de Cuadrillas'
        ordering = ['empresa', '-fecha', 'cuadrilla']
        indexes = [
            models.Index(fields=['empresa', 'fecha', 'turno']),
            models.Index(fields=['empresa', 'cuadrilla', 'fecha']),
            models.Index(fields=['frente_trabajo', 'fecha']),
        ]
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'cuadrilla', 'fecha', 'turno'], name='unique_calendario_cuadrilla_por_empresa')
        ]

    def __str__(self):
        return f"{self.cuadrilla.codigo} - {self.frente_trabajo.codigo} ({self.fecha} - {self.get_turno_display()})"

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Validar que la cuadrilla esté activa
        if self.cuadrilla and not self.cuadrilla.activa:
            raise ValidationError({
                'cuadrilla': 'No se puede asignar una cuadrilla inactiva'
            })

        # Validar que el frente esté activo
        if self.frente_trabajo and self.frente_trabajo.estado != 'ACTIVO':
            raise ValidationError({
                'frente_trabajo': 'No se puede asignar a un frente que no está activo'
            })

        # Validar que no haya múltiples cuadrillas en el mismo frente/turno/día
        if self.cuadrilla_id and self.frente_trabajo_id and self.fecha and self.turno:
            duplicados = CalendarioCuadrilla.objects.filter(
                frente_trabajo=self.frente_trabajo,
                fecha=self.fecha,
                turno=self.turno
            ).exclude(pk=self.pk)

            if duplicados.exists():
                raise ValidationError(
                    f'Ya existe una cuadrilla asignada al frente {self.frente_trabajo.codigo} '
                    f'el {self.fecha} en turno {self.get_turno_display()}'
                )
