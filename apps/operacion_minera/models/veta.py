"""
Modelo Veta - Yacimiento mineralizado
"""
from django.db import models
from django.core.validators import MinValueValidator
from apps.operacion_minera.choices import EstadoVeta


class Veta(models.Model):
    """
    Representa un yacimiento mineralizado longitudinal.

    Las vetas son las fuentes de mineral y pueden tener múltiples
    frentes de trabajo extrayendo de diferentes puntos y direcciones.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='vetas')

    codigo = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='Código',
        help_text='Código único de la veta (ej: VETA-SJ, VETA-CAR)'
    )
    nombre = models.CharField(
        max_length=200,
        verbose_name='Nombre',
        help_text='Nombre descriptivo de la veta (ej: Veta San José)'
    )
    descripcion = models.TextField(
        blank=True,
        verbose_name='Descripción',
        help_text='Características geológicas, mineralización, etc.'
    )

    # Datos técnicos
    potencia_promedio = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,  # Se calcula automáticamente
        verbose_name='Potencia Promedio (m)',
        help_text='Calculada automáticamente desde operaciones diarias'
    )

    # Estado y fechas
    estado = models.CharField(
        max_length=20,
        choices=EstadoVeta.choices,
        default=EstadoVeta.EN_EXPLORACION,
        verbose_name='Estado'
    )
    fecha_descubrimiento = models.DateField(
        verbose_name='Fecha de Descubrimiento'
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
        verbose_name = 'Veta'
        verbose_name_plural = 'Vetas'
        ordering = ['empresa', 'codigo']
        indexes = [
            models.Index(fields=['empresa', 'codigo']),
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['empresa', 'nombre']),
        ]
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'codigo'], name='unique_veta_codigo_por_empresa')
        ]

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"

    def calcular_potencia_promedio(self):
        """
        Calcula la potencia promedio desde las operaciones diarias
        que reportaron potencia de veta.
        """
        from django.db.models import Avg
        from apps.operacion_minera.models.operacion import OperacionDiaria

        promedio = OperacionDiaria.objects.filter(
            veta=self,
            potencia_veta_metros__isnull=False
        ).aggregate(
            promedio=Avg('potencia_veta_metros')
        )['promedio']

        if promedio:
            self.potencia_promedio = promedio
            self.save(update_fields=['potencia_promedio', 'ultima_actualizacion'])

        return promedio

    @property
    def frentes_activos(self):
        """Retorna el número de frentes activos en esta veta"""
        return self.frentes.filter(estado='ACTIVO').count()

    @property
    def total_produccion_mineral(self):
        """
        Retorna el total de toneladas de mineral extraídas de esta veta
        """
        from django.db.models import Sum
        from apps.operacion_minera.models.operacion import OperacionDiaria

        total = OperacionDiaria.objects.filter(
            veta=self
        ).aggregate(
            total=Sum('toneladas_mineral')
        )['total']

        return total or 0

    @property
    def avance_total_metros(self):
        """Retorna el avance total en metros en todos los frentes de esta veta"""
        from django.db.models import Sum

        total = self.frentes.filter(
            estado='ACTIVO'
        ).aggregate(
            total=Sum('avance_metros_lineales')
        )['total']

        return total or 0
