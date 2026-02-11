"""
Modelo de Alertas para notificaciones automáticas

FASE 9: Sistema de alertas que detecta automáticamente:
- Cuadrillas incompletas
- Frentes sin supervisor
- Rotación de turnos pendiente
- Operaciones sin registrar
- Incidentes reportados
"""
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from apps.operacion_minera.choices import TipoAlerta, PrioridadAlerta, EstadoAlerta


class Alerta(models.Model):
    """
    Alerta del sistema de operación minera.

    Las alertas se generan automáticamente mediante signals cuando se detectan
    condiciones que requieren atención.
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='alertas_operacion')

    # Identificación
    titulo = models.CharField(
        max_length=200,
        verbose_name='Título',
        help_text='Título descriptivo de la alerta'
    )
    descripcion = models.TextField(
        verbose_name='Descripción',
        help_text='Descripción detallada del problema o situación'
    )

    # Clasificación
    tipo = models.CharField(
        max_length=50,
        choices=TipoAlerta.choices,
        verbose_name='Tipo de Alerta',
        help_text='Categoría de la alerta'
    )
    prioridad = models.CharField(
        max_length=20,
        choices=PrioridadAlerta.choices,
        default=PrioridadAlerta.MEDIA,
        verbose_name='Prioridad',
        help_text='Nivel de urgencia de la alerta'
    )
    estado = models.CharField(
        max_length=20,
        choices=EstadoAlerta.choices,
        default=EstadoAlerta.PENDIENTE,
        verbose_name='Estado',
        help_text='Estado actual de la alerta'
    )

    # Contexto (enlaces opcionales a entidades relacionadas)
    cuadrilla = models.ForeignKey(
        'Cuadrilla',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='alertas',
        verbose_name='Cuadrilla Relacionada'
    )
    frente_trabajo = models.ForeignKey(
        'FrenteTrabajo',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='alertas',
        verbose_name='Frente de Trabajo Relacionado'
    )
    operacion = models.ForeignKey(
        'OperacionDiaria',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='alertas',
        verbose_name='Operación Relacionada'
    )

    # Gestión
    fecha_generacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Generación'
    )
    fecha_visto = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de Lectura',
        help_text='Cuándo fue vista la alerta por primera vez'
    )
    visto_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='alertas_vistas',
        verbose_name='Visto Por'
    )

    fecha_resolucion = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de Resolución'
    )
    resuelto_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='alertas_resueltas',
        verbose_name='Resuelto Por'
    )
    notas_resolucion = models.TextField(
        blank=True,
        verbose_name='Notas de Resolución',
        help_text='Descripción de cómo se resolvió la alerta'
    )

    # Autodescartar
    auto_descartada = models.BooleanField(
        default=False,
        verbose_name='Auto-descartada',
        help_text='True si la alerta se resolvió automáticamente'
    )

    class Meta:
        verbose_name = 'Alerta'
        verbose_name_plural = 'Alertas'
        ordering = ['empresa', '-fecha_generacion', '-prioridad']
        indexes = [
            models.Index(fields=['empresa', 'estado', '-fecha_generacion'], name='idx_alerta_emp_estado_fecha'),
            models.Index(fields=['empresa', 'tipo', 'prioridad'], name='idx_alerta_emp_tipo_prioridad'),
            models.Index(fields=['empresa', 'cuadrilla', 'estado'], name='idx_alerta_emp_cuadrilla'),
            models.Index(fields=['empresa', 'frente_trabajo', 'estado'], name='idx_alerta_emp_frente'),
        ]

    def __str__(self):
        return f"[{self.get_prioridad_display()}] {self.titulo}"

    def marcar_como_vista(self, usuario):
        """Marca la alerta como vista por un usuario"""
        if not self.fecha_visto:
            self.fecha_visto = timezone.now()
            self.visto_por = usuario
            if self.estado == EstadoAlerta.PENDIENTE:
                self.estado = EstadoAlerta.EN_REVISION
            self.save()

    def resolver(self, usuario, notas=''):
        """Marca la alerta como resuelta"""
        self.estado = EstadoAlerta.RESUELTA
        self.fecha_resolucion = timezone.now()
        self.resuelto_por = usuario
        self.notas_resolucion = notas
        self.save()

    def descartar(self, usuario, notas=''):
        """Descarta la alerta sin resolverla"""
        self.estado = EstadoAlerta.DESCARTADA
        self.fecha_resolucion = timezone.now()
        self.resuelto_por = usuario
        self.notas_resolucion = notas
        self.save()

    def auto_descartar(self, motivo=''):
        """
        Descarta automáticamente la alerta.
        Usado cuando la condición que generó la alerta se resolvió por sí misma.
        """
        self.estado = EstadoAlerta.DESCARTADA
        self.fecha_resolucion = timezone.now()
        self.auto_descartada = True
        self.notas_resolucion = f"Auto-descartada: {motivo}"
        self.save()

    @property
    def tiempo_sin_resolver(self):
        """Retorna el tiempo transcurrido desde la generación sin resolverse"""
        if self.estado in [EstadoAlerta.RESUELTA, EstadoAlerta.DESCARTADA]:
            return None

        ahora = timezone.now()
        delta = ahora - self.fecha_generacion
        return delta

    @property
    def dias_sin_resolver(self):
        """Retorna los días transcurridos sin resolverse"""
        tiempo = self.tiempo_sin_resolver
        return tiempo.days if tiempo else 0

    @property
    def es_critica(self):
        """Retorna True si la alerta es de prioridad alta y no está resuelta"""
        return (
            self.prioridad == PrioridadAlerta.ALTA and
            self.estado not in [EstadoAlerta.RESUELTA, EstadoAlerta.DESCARTADA]
        )

    @property
    def url_admin(self):
        """Retorna la URL del admin de la entidad relacionada"""
        if self.cuadrilla:
            return f"/admin/operacion_minera/cuadrilla/{self.cuadrilla.id}/change/"
        elif self.frente_trabajo:
            return f"/admin/operacion_minera/frentetrabajo/{self.frente_trabajo.id}/change/"
        elif self.operacion:
            return f"/admin/operacion_minera/operaciondiaria/{self.operacion.id}/change/"
        return None
