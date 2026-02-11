"""
Modelo Empresa - Entidad central del sistema multi-tenant

Cada empresa tiene sus propios datos completamente aislados:
- Personal (trabajadores, cargos, regímenes)
- Finanzas (socios, cuentas, egresos)
- Operación Minera (labores, frentes, cuadrillas, operaciones)
"""
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinLengthValidator, MaxLengthValidator
from django.utils import timezone


class Empresa(models.Model):
    """
    Empresa minera que usa el sistema MinERP.

    Reglas:
    - Una empresa tiene datos completamente separados de otras
    - Usuarios pueden tener acceso a múltiples empresas (via AccesoEmpresa)
    - Superusuarios tienen acceso TOTAL a todas las empresas
    """

    # Colores predefinidos para identificación visual de empresas
    COLORES_EMPRESA = [
        ('#a855f7', '🟣 Morado (Purple)'),      # Purple 500 - Default
        ('#3b82f6', '🔵 Azul (Blue)'),          # Blue 500
        ('#10b981', '🟢 Verde (Green)'),        # Emerald 500
        ('#f59e0b', '🟡 Naranja (Amber)'),      # Amber 500
        ('#ef4444', '🔴 Rojo (Red)'),           # Red 500
        ('#ec4899', '🩷 Rosa (Pink)'),          # Pink 500
        ('#8b5cf6', '🟪 Violeta (Violet)'),     # Violet 500
        ('#06b6d4', '🔷 Cyan (Cyan)'),          # Cyan 500
    ]

    # ========== Identificación ==========
    nombre_comercial = models.CharField(
        max_length=200,
        verbose_name='Nombre Comercial',
        help_text='Nombre con el que se conoce la empresa (ej: Mi Empresa Minera)'
    )

    razon_social = models.CharField(
        max_length=300,
        verbose_name='Razón Social',
        help_text='Razón social completa registrada (ej: Mi Empresa Minera S.A.C.)'
    )

    ruc = models.CharField(
        max_length=11,
        unique=True,
        validators=[MinLengthValidator(11), MaxLengthValidator(11)],
        verbose_name='RUC',
        help_text='Registro Único de Contribuyentes (11 dígitos)'
    )

    # ========== Branding ==========
    logo = models.ImageField(
        upload_to='empresas/logos/',
        null=True,
        blank=True,
        verbose_name='Logo',
        help_text='Logo de la empresa (se mostrará en navbar si está disponible)'
    )

    color_principal = models.CharField(
        max_length=7,
        choices=COLORES_EMPRESA,
        default='#a855f7',  # Purple 500
        verbose_name='Color Principal',
        help_text='Color para identificar visualmente la empresa en el sistema'
    )

    # ========== Configuración ==========
    configuracion = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Configuración Adicional',
        help_text='Configuraciones específicas de la empresa en formato JSON'
    )

    # ========== Estado ==========
    activa = models.BooleanField(
        default=True,
        verbose_name='Activa',
        help_text='Si está inactiva, los usuarios no podrán acceder a sus datos'
    )

    es_demo = models.BooleanField(
        default=False,
        verbose_name='Es Empresa Demo',
        help_text='Empresa de demostración con datos de ejemplo. Se elimina al crear la primera empresa real.'
    )

    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )

    fecha_desactivacion = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de Desactivación',
        help_text='Fecha en que la empresa fue desactivada'
    )

    # ========== Metadata ==========
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='empresas_creadas',
        verbose_name='Creado Por'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Registro en Sistema'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Última Actualización'
    )

    class Meta:
        verbose_name = 'Empresa'
        verbose_name_plural = 'Empresas'
        ordering = ['nombre_comercial']
        indexes = [
            models.Index(fields=['activa', 'nombre_comercial'], name='idx_empresa_activa'),
            models.Index(fields=['ruc'], name='idx_empresa_ruc'),
        ]

    def __str__(self):
        return self.nombre_comercial

    def desactivar(self, usuario=None):
        """Desactiva la empresa y registra quién y cuándo"""
        self.activa = False
        self.fecha_desactivacion = timezone.now()
        if usuario:
            self.configuracion['desactivado_por'] = usuario.username
        self.save()

    def activar(self):
        """Reactiva la empresa"""
        self.activa = True
        self.fecha_desactivacion = None
        self.save()

    @property
    def tiene_logo(self):
        """Retorna True si la empresa tiene logo cargado"""
        return bool(self.logo)

    @property
    def total_usuarios(self):
        """Retorna la cantidad de usuarios con acceso a esta empresa"""
        return self.accesos_usuario.filter(activo=True).count()
