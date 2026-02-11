"""
Modelo Labor - Punto de acceso a la mina
"""
from django.db import models
from django.core.validators import MinValueValidator
from apps.operacion_minera.choices import TipoLabor, EstadoLabor


class Labor(models.Model):
    """
    Representa un punto de acceso a la mina (socavón, rampa, pique).

    Una labor es el punto de entrada principal desde donde se accede
    a los frentes de trabajo, ya sean en vetas o cruceros.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='labores')

    codigo = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='Código',
        help_text='Código único de la labor (ej: SOC-001, RAMPA-001)'
    )
    nombre = models.CharField(
        max_length=200,
        verbose_name='Nombre',
        help_text='Nombre descriptivo de la labor'
    )
    tipo_labor = models.CharField(
        max_length=20,
        choices=TipoLabor.choices,
        default=TipoLabor.SOCAVON,
        verbose_name='Tipo de Labor'
    )

    # Ubicación
    nivel_acceso_msnm = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        verbose_name='Nivel de Acceso (msnm)',
        help_text='Metros sobre el nivel del mar'
    )
    coordenada_x = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='Coordenada X (UTM)',
        help_text='Coordenada UTM Este'
    )
    coordenada_y = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='Coordenada Y (UTM)',
        help_text='Coordenada UTM Norte'
    )

    # Estado y fechas
    estado = models.CharField(
        max_length=20,
        choices=EstadoLabor.choices,
        default=EstadoLabor.ACTIVA,
        verbose_name='Estado'
    )
    fecha_apertura = models.DateField(
        verbose_name='Fecha de Apertura'
    )
    fecha_cierre = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Cierre'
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
        verbose_name = 'Labor'
        verbose_name_plural = 'Labores'
        ordering = ['empresa', 'codigo']
        indexes = [
            models.Index(fields=['empresa', 'codigo']),
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['empresa', 'tipo_labor']),
        ]
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'codigo'], name='unique_labor_codigo_por_empresa')
        ]

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"

    def clean(self):
        """Validaciones del modelo"""
        from django.core.exceptions import ValidationError

        # Validar fechas
        if self.fecha_cierre and self.fecha_apertura:
            if self.fecha_cierre < self.fecha_apertura:
                raise ValidationError({
                    'fecha_cierre': 'La fecha de cierre no puede ser anterior a la fecha de apertura'
                })

        # Si está cerrada, debe tener fecha de cierre
        if self.estado == EstadoLabor.CERRADA and not self.fecha_cierre:
            raise ValidationError({
                'fecha_cierre': 'Debe especificar la fecha de cierre para labores cerradas'
            })

    @property
    def frentes_activos(self):
        """Retorna el número de frentes activos en esta labor"""
        return self.frentes.filter(estado='ACTIVO').count()

    @property
    def esta_activa(self):
        """Verifica si la labor está activa"""
        return self.estado == EstadoLabor.ACTIVA
