"""
Modelos de configuración del sistema
"""
from django.db import models
from django.core.validators import MinValueValidator


class ConfiguracionSupervisores(models.Model):
    """
    Configuración global para alertas de supervisores.

    Define el máximo de frentes que puede supervisar una persona
    y configuración de alertas.
    """
    # Multi-tenant (OneToOne - una configuración por empresa)
    empresa = models.OneToOneField('core.Empresa', on_delete=models.PROTECT, related_name='configuracion_supervisores')

    max_frentes_por_supervisor = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        verbose_name='Máximo de Frentes por Supervisor',
        help_text='Dejar vacío para no limitar'
    )
    alerta_activa = models.BooleanField(
        default=False,
        verbose_name='Alerta Activa',
        help_text='Activar alertas cuando se exceda el máximo'
    )
    dias_anticipacion_alerta = models.PositiveIntegerField(
        default=7,
        validators=[MinValueValidator(1)],
        verbose_name='Días de Anticipación',
        help_text='Días de anticipación para alertas'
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
    ultima_actualizacion = models.DateTimeField(
        auto_now=True,
        verbose_name='Última Actualización'
    )

    class Meta:
        verbose_name = 'Configuración de Supervisores'
        verbose_name_plural = 'Configuración de Supervisores'
        ordering = ['empresa']

    def __str__(self):
        if self.max_frentes_por_supervisor:
            return f"{self.empresa.nombre_comercial} - Máximo: {self.max_frentes_por_supervisor} frentes/supervisor"
        return f"{self.empresa.nombre_comercial} - Sin límite configurado"

    @classmethod
    def get_configuracion(cls, empresa):
        """Obtener o crear la configuración para una empresa"""
        obj, created = cls.objects.get_or_create(empresa=empresa)
        return obj
