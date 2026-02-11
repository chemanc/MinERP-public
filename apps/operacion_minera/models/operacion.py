"""
Modelo OperacionDiaria - Registro de producción por turno
"""
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from apps.operacion_minera.choices import TurnoTrabajo


class OperacionDiaria(models.Model):
    """
    Registro diario de operaciones de una cuadrilla en un frente.

    Captura toda la información de producción por turno:
    1. Identificación (cuadrilla, frente, fecha, turno)
    2. Avance (metros lineales, verticales)
    3. Producción (mineral, desmonte)
    4. Potencia de veta
    5. Maquinaria utilizada
    6. Observaciones
    """
    # Multi-tenant
    empresa = models.ForeignKey('core.Empresa', on_delete=models.PROTECT, related_name='operaciones_diarias')

    # ==========================================
    # 1. IDENTIFICACIÓN
    # ==========================================
    cuadrilla = models.ForeignKey(
        'operacion_minera.Cuadrilla',
        on_delete=models.PROTECT,
        related_name='operaciones',
        verbose_name='Cuadrilla'
    )
    frente_trabajo = models.ForeignKey(
        'operacion_minera.FrenteTrabajo',
        on_delete=models.PROTECT,
        related_name='operaciones',
        verbose_name='Frente de Trabajo'
    )
    veta = models.ForeignKey(
        'operacion_minera.Veta',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='operaciones',
        verbose_name='Veta',
        help_text='NULL si es crucero (estéril)'
    )

    fecha = models.DateField(
        verbose_name='Fecha',
        help_text='Fecha de la operación'
    )
    turno = models.CharField(
        max_length=20,
        choices=TurnoTrabajo.choices,
        verbose_name='Turno'
    )

    # ==========================================
    # 2. AVANCE
    # ==========================================
    avance_metros_lineales = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name='Avance Lineal (m)',
        help_text='Metros lineales avanzados en el turno'
    )
    avance_metros_verticales = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name='Avance Vertical (m)',
        help_text='Metros verticales avanzados (para chimeneas/piques)'
    )

    # ==========================================
    # 3. PRODUCCIÓN
    # ==========================================
    toneladas_mineral = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name='Mineral (TN)',
        help_text='Toneladas de mineral extraído'
    )
    toneladas_desmonte = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name='Desmonte (TN)',
        help_text='Toneladas de desmonte (material estéril)'
    )

    # Leyes minerales (opcionales, para control de calidad)
    ley_oro_gpt = models.DecimalField(
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        verbose_name='Ley Au (g/TN)',
        help_text='Gramos de oro por tonelada'
    )
    ley_plata_gpt = models.DecimalField(
        max_digits=8,
        decimal_places=3,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        verbose_name='Ley Ag (g/TN)',
        help_text='Gramos de plata por tonelada'
    )
    ley_cobre_porcentaje = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='Ley Cu (%)',
        help_text='Porcentaje de cobre'
    )
    ley_plomo_porcentaje = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='Ley Pb (%)',
        help_text='Porcentaje de plomo'
    )
    ley_zinc_porcentaje = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='Ley Zn (%)',
        help_text='Porcentaje de zinc'
    )

    # ==========================================
    # 4. POTENCIA DE VETA
    # ==========================================
    potencia_veta_metros = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        verbose_name='Potencia de Veta (m)',
        help_text='Ancho de la veta en el punto de extracción'
    )

    # ==========================================
    # 5. MAQUINARIA UTILIZADA
    # ==========================================
    perforadora_utilizada = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Perforadora',
        help_text='Código o nombre de la perforadora utilizada'
    )
    winche_utilizado = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Winche',
        help_text='Código o nombre del winche utilizado'
    )
    locomotora_utilizada = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Locomotora',
        help_text='Código o nombre de la locomotora utilizada'
    )
    ventilador_utilizado = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Ventilador',
        help_text='Código o nombre del ventilador utilizado'
    )

    # ==========================================
    # 6. OBSERVACIONES Y DETALLES
    # ==========================================
    observaciones = models.TextField(
        blank=True,
        verbose_name='Observaciones',
        help_text='Incidencias, detalles técnicos, problemas encontrados, etc.'
    )

    # Indicadores de estado
    hubo_incidentes = models.BooleanField(
        default=False,
        verbose_name='Hubo Incidentes',
        help_text='Marcar si hubo algún incidente de seguridad o operativo'
    )
    descripcion_incidentes = models.TextField(
        blank=True,
        verbose_name='Descripción de Incidentes'
    )

    # ==========================================
    # METADATOS
    # ==========================================
    registrado_por = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='operaciones_registradas',
        verbose_name='Registrado Por',
        help_text='Usuario que registró la operación'
    )
    fecha_registro = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Registro'
    )
    ultima_actualizacion = models.DateTimeField(
        auto_now=True,
        verbose_name='Última Actualización'
    )

    class Meta:
        verbose_name = 'Operación Diaria'
        verbose_name_plural = 'Operaciones Diarias'
        ordering = ['empresa', '-fecha', '-turno', 'frente_trabajo']
        indexes = [
            models.Index(fields=['empresa', 'fecha', 'turno']),
            models.Index(fields=['empresa', 'frente_trabajo', 'fecha']),
            models.Index(fields=['empresa', 'veta', 'fecha']),
            models.Index(fields=['empresa', 'cuadrilla', 'fecha']),
        ]
        constraints = [
            models.UniqueConstraint(fields=['empresa', 'cuadrilla', 'fecha', 'turno'], name='unique_operacion_por_empresa')
        ]

    def __str__(self):
        return f"{self.cuadrilla.codigo} - {self.frente_trabajo.codigo} ({self.fecha} - {self.get_turno_display()})"

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Si el frente es un crucero, NO debe tener veta
        if self.frente_trabajo and self.frente_trabajo.tipo_frente == 'CRUCERO':
            if self.veta:
                raise ValidationError({
                    'veta': 'Un crucero (estéril) no debe tener veta asignada'
                })
        else:
            # Si NO es crucero, DEBE tener veta
            if not self.veta and self.frente_trabajo:
                raise ValidationError({
                    'veta': f'El frente {self.frente_trabajo.codigo} debe tener veta asignada'
                })

        # Si hay incidentes, debe haber descripción
        if self.hubo_incidentes and not self.descripcion_incidentes:
            raise ValidationError({
                'descripcion_incidentes': 'Debe describir los incidentes ocurridos'
            })

        # Validar que la cuadrilla esté activa
        if self.cuadrilla and not self.cuadrilla.activa:
            raise ValidationError({
                'cuadrilla': f'La cuadrilla {self.cuadrilla.codigo} no está activa'
            })

        # Validar que el frente esté activo
        if self.frente_trabajo and self.frente_trabajo.estado != 'ACTIVO':
            raise ValidationError({
                'frente_trabajo': f'El frente {self.frente_trabajo.codigo} no está activo'
            })

        # Validar que la veta esté activa (si aplica)
        if self.veta and self.veta.estado not in ['EN_EXPLORACION', 'ACTIVO']:
            raise ValidationError({
                'veta': f'La veta {self.veta.codigo} no está en estado válido para operaciones'
            })

    def save(self, *args, **kwargs):
        """Procesar antes de guardar"""
        # Si no se especifica veta, intentar obtenerla del frente
        if not self.veta and self.frente_trabajo and self.frente_trabajo.veta:
            self.veta = self.frente_trabajo.veta

        super().save(*args, **kwargs)

    @property
    def produccion_total(self):
        """Total de toneladas extraídas (mineral + desmonte)"""
        return self.toneladas_mineral + self.toneladas_desmonte

    @property
    def ratio_mineral_desmonte(self):
        """Ratio mineral/desmonte"""
        if self.toneladas_desmonte > 0:
            return self.toneladas_mineral / self.toneladas_desmonte
        return None

    @property
    def rendimiento_avance(self):
        """Metros avanzados por tonelada extraída"""
        if self.produccion_total > 0:
            return self.avance_metros_lineales / self.produccion_total
        return None

    @property
    def valor_estimado_oro(self):
        """Valor estimado del oro extraído (en gramos)"""
        if self.ley_oro_gpt and self.toneladas_mineral > 0:
            return self.ley_oro_gpt * self.toneladas_mineral
        return None

    @property
    def valor_estimado_plata(self):
        """Valor estimado de la plata extraída (en gramos)"""
        if self.ley_plata_gpt and self.toneladas_mineral > 0:
            return self.ley_plata_gpt * self.toneladas_mineral
        return None
