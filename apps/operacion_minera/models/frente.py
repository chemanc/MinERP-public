"""
Modelos relacionados con Frentes de Trabajo
"""
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from apps.operacion_minera.choices import (
    TipoFrente, EstadoFrente, TipoSupervision
)


class FrenteTrabajo(models.Model):
    """
    Representa un punto específico donde trabaja una cuadrilla.

    Un frente puede ser:
    - En veta (mineralizado): horizontal, chimenea, pique, rampa
    - En crucero (estéril): atravesando material estéril para encontrar vetas

    Los frentes tienen jerarquía: un frente puede derivar de otro (frente_padre).
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='frentes_trabajo')

    codigo = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='Código',
        help_text='Código único del frente (ej: FT-001, CH-SJ-01)'
    )
    nombre = models.CharField(
        max_length=200,
        verbose_name='Nombre',
        help_text='Nombre descriptivo del frente'
    )

    # Relaciones jerárquicas
    labor = models.ForeignKey(
        'operacion_minera.Labor',
        on_delete=models.PROTECT,
        related_name='frentes',
        verbose_name='Labor',
        help_text='Labor desde donde se accede a este frente'
    )
    frente_padre = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='frentes_hijos',
        verbose_name='Frente Padre',
        help_text='Frente del cual deriva este (si aplica)'
    )
    veta = models.ForeignKey(
        'operacion_minera.Veta',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='frentes',
        verbose_name='Veta',
        help_text='Veta en la que se trabaja (NULL si es crucero en estéril)'
    )

    # Tipo y características
    tipo_frente = models.CharField(
        max_length=20,
        choices=TipoFrente.choices,
        default=TipoFrente.EN_FRENTE,
        verbose_name='Tipo de Frente'
    )
    angulo_rampa = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(90)],
        verbose_name='Ángulo de Rampa (°)',
        help_text='Solo para rampas: ángulo de inclinación en grados'
    )

    # Avance y ubicación (calculados automáticamente desde OperacionDiaria)
    avance_metros_lineales = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name='Avance Lineal Acumulado (m)',
        help_text='Metros lineales totales avanzados'
    )
    avance_vertical_metros = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='Avance Vertical (m)',
        help_text='Positivo: hacia arriba (chimenea) / Negativo: hacia abajo (pique)'
    )
    nivel_actual_msnm = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='Nivel Actual (msnm)',
        help_text='Calculado: nivel_acceso + avance_vertical'
    )

    # Estado y fechas
    estado = models.CharField(
        max_length=20,
        choices=EstadoFrente.choices,
        default=EstadoFrente.ACTIVO,
        verbose_name='Estado'
    )
    fecha_inicio = models.DateField(
        verbose_name='Fecha de Inicio'
    )
    fecha_cierre = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Cierre'
    )
    motivo_cierre = models.TextField(
        blank=True,
        verbose_name='Motivo de Cierre',
        help_text='Razón por la cual se cerró el frente'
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
        verbose_name = 'Frente de Trabajo'
        verbose_name_plural = 'Frentes de Trabajo'
        ordering = ['empresa', 'codigo']
        indexes = [
            models.Index(fields=['empresa', 'codigo']),
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['empresa', 'labor', 'estado']),
            models.Index(fields=['empresa', 'veta', 'estado']),
            models.Index(fields=['empresa', 'tipo_frente']),
        ]
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'codigo'], name='unique_frente_codigo_por_empresa')
        ]

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Validar jerarquía (no circular)
        if self.frente_padre:
            if self.frente_padre == self:
                raise ValidationError({
                    'frente_padre': 'Un frente no puede ser padre de sí mismo'
                })

            # Verificar que padre pertenece a misma labor
            if self.frente_padre.labor != self.labor:
                raise ValidationError({
                    'frente_padre': 'El frente padre debe pertenecer a la misma labor'
                })

        # Validar tipo CRUCERO
        if self.tipo_frente == TipoFrente.CRUCERO and self.veta:
            raise ValidationError({
                'veta': 'Un crucero no puede tener veta asignada (está en material estéril)'
            })

        # Validar ángulo de rampa
        if self.tipo_frente == TipoFrente.RAMPA:
            if not self.angulo_rampa:
                raise ValidationError({
                    'angulo_rampa': 'Debe especificar el ángulo de inclinación para rampas'
                })
            if not (5 <= self.angulo_rampa <= 45):
                raise ValidationError({
                    'angulo_rampa': 'El ángulo debe estar entre 5° y 45°'
                })

        # Validar fechas
        if self.fecha_cierre and self.fecha_inicio:
            if self.fecha_cierre < self.fecha_inicio:
                raise ValidationError({
                    'fecha_cierre': 'La fecha de cierre no puede ser anterior a la fecha de inicio'
                })

        # Si está cerrado, debe tener fecha y motivo
        if self.estado == EstadoFrente.CERRADO:
            if not self.fecha_cierre:
                raise ValidationError({
                    'fecha_cierre': 'Debe especificar la fecha de cierre'
                })
            if not self.motivo_cierre:
                raise ValidationError({
                    'motivo_cierre': 'Debe especificar el motivo de cierre'
                })

    def save(self, *args, **kwargs):
        """Calcular nivel actual antes de guardar"""
        if self.avance_vertical_metros and self.labor:
            self.nivel_actual_msnm = self.labor.nivel_acceso_msnm + self.avance_vertical_metros
        else:
            self.nivel_actual_msnm = self.labor.nivel_acceso_msnm if self.labor else None

        super().save(*args, **kwargs)

    @property
    def es_crucero(self):
        """Verifica si es un crucero (sin veta)"""
        return self.tipo_frente == TipoFrente.CRUCERO or self.veta is None

    @property
    def supervisores_actuales(self):
        """Retorna supervisores actualmente asignados"""
        return self.supervisores.filter(fecha_fin__isnull=True)

    @property
    def cuadrillas_actuales(self):
        """Retorna cuadrillas trabajando actualmente en este frente"""
        from django.utils import timezone
        today = timezone.now().date()

        return self.calendarios.filter(
            fecha=today,
            estado='TRABAJANDO'
        ).values_list('cuadrilla', flat=True).distinct()

    @property
    def tiene_frentes_hijos(self):
        """Verifica si tiene frentes derivados"""
        return self.frentes_hijos.exists()


class SupervisorFrenteTrabajo(models.Model):
    """
    Asignación de supervisores a frentes de trabajo.

    Mantiene historial de supervisores con fechas de inicio y fin.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='supervisores_frente')

    frente_trabajo = models.ForeignKey(
        FrenteTrabajo,
        on_delete=models.CASCADE,
        related_name='supervisores',
        verbose_name='Frente de Trabajo'
    )
    supervisor = models.ForeignKey(
        'personal.Trabajador',
        on_delete=models.PROTECT,
        limit_choices_to={'cargo_actual__nivel_jerarquico__in': [3, 4, 5]},
        related_name='frentes_supervisados',
        verbose_name='Supervisor',
        help_text='Trabajador con nivel jerárquico 3, 4 o 5'
    )

    # Periodo de supervisión
    fecha_inicio = models.DateField(
        verbose_name='Fecha de Inicio'
    )
    fecha_fin = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Fin',
        help_text='Dejar vacío si está actualmente supervisando'
    )

    tipo_supervision = models.CharField(
        max_length=20,
        choices=TipoSupervision.choices,
        default=TipoSupervision.PRINCIPAL,
        verbose_name='Tipo de Supervisión'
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
        verbose_name = 'Supervisor de Frente'
        verbose_name_plural = 'Supervisores de Frentes'
        ordering = ['empresa', '-fecha_inicio']
        indexes = [
            models.Index(fields=['empresa', 'frente_trabajo', 'fecha_fin']),
            models.Index(fields=['empresa', 'supervisor', 'fecha_fin']),
        ]
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'frente_trabajo', 'supervisor', 'fecha_inicio'], name='unique_supervisor_frente_por_empresa')
        ]

    def __str__(self):
        estado = "Activo" if not self.fecha_fin else f"Hasta {self.fecha_fin}"
        return f"{self.supervisor} - {self.frente_trabajo.codigo} ({estado})"

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Validar fechas
        if self.fecha_fin and self.fecha_inicio:
            if self.fecha_fin < self.fecha_inicio:
                raise ValidationError({
                    'fecha_fin': 'La fecha de fin no puede ser anterior a la fecha de inicio'
                })

        # Validar nivel jerárquico del supervisor
        if self.supervisor and self.supervisor.cargo_actual:
            if self.supervisor.cargo_actual.nivel_jerarquico not in [3, 4, 5]:
                raise ValidationError({
                    'supervisor': 'El supervisor debe tener un cargo de nivel jerárquico 3, 4 o 5'
                })

    @property
    def esta_activo(self):
        """Verifica si la supervisión está activa"""
        return self.fecha_fin is None


class CruceVeta(models.Model):
    """
    Registro de vetas encontradas desde un crucero.

    Cuando un crucero atraviesa material estéril y encuentra una veta,
    se registra el cruce y se pueden generar nuevos frentes.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='cruces_veta')

    crucero = models.ForeignKey(
        FrenteTrabajo,
        on_delete=models.CASCADE,
        limit_choices_to={'tipo_frente': TipoFrente.CRUCERO},
        related_name='cruces_veta',
        verbose_name='Crucero',
        help_text='Frente tipo crucero que encontró la veta'
    )
    veta = models.ForeignKey(
        'operacion_minera.Veta',
        on_delete=models.PROTECT,
        related_name='cruces',
        verbose_name='Veta Encontrada'
    )

    # Datos del cruce
    metros_avance_al_cruce = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name='Metros de Avance al Cruce',
        help_text='Cuántos metros había avanzado el crucero al encontrar la veta'
    )
    fecha_cruce = models.DateField(
        verbose_name='Fecha del Cruce'
    )
    potencia_inicial = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name='Potencia Inicial (m)',
        help_text='Primera medición de potencia al cruzar la veta'
    )

    # Frentes generados tras el cruce
    frentes_generados = models.ManyToManyField(
        FrenteTrabajo,
        blank=True,
        related_name='cruce_origen',
        verbose_name='Frentes Generados',
        help_text='Frentes creados tras descubrir esta veta (ej: izquierda, derecha)'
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
        verbose_name = 'Cruce de Veta'
        verbose_name_plural = 'Cruces de Vetas'
        ordering = ['empresa', '-fecha_cruce']
        indexes = [
            models.Index(fields=['empresa', 'crucero', 'fecha_cruce']),
            models.Index(fields=['empresa', 'veta', 'fecha_cruce']),
        ]
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'crucero', 'veta'], name='unique_cruce_veta_por_empresa')
        ]

    def __str__(self):
        return f"{self.crucero.codigo} cruzó {self.veta.nombre} a {self.metros_avance_al_cruce}m"

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Validar que el frente es realmente un crucero
        if self.crucero and self.crucero.tipo_frente != TipoFrente.CRUCERO:
            raise ValidationError({
                'crucero': 'Debe seleccionar un frente tipo CRUCERO'
            })

        # Validar que metros de avance no exceden el avance actual del crucero
        if self.crucero and self.metros_avance_al_cruce > self.crucero.avance_metros_lineales:
            raise ValidationError({
                'metros_avance_al_cruce': f'No puede exceder el avance actual del crucero ({self.crucero.avance_metros_lineales}m)'
            })
