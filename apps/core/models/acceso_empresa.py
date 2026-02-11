"""
Modelo AccesoEmpresa - Relación Many-to-Many entre Usuario y Empresa

Permite que un usuario tenga acceso a múltiples empresas con diferentes roles.
"""
from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError


class RolEmpresa(models.TextChoices):
    """Roles disponibles para usuarios en una empresa"""
    ADMINISTRADOR = 'ADMINISTRADOR', 'Administrador'
    SUPERVISOR = 'SUPERVISOR', 'Supervisor'
    VISUALIZADOR = 'VISUALIZADOR', 'Visualizador'


class AccesoEmpresa(models.Model):
    """
    Acceso de un usuario a una empresa con rol específico.

    Reglas:
    - Un usuario puede tener acceso a múltiples empresas
    - Un usuario puede tener diferentes roles en diferentes empresas
    - Solo un registro activo por usuario-empresa (unique_together)
    - Superusuarios NO necesitan AccesoEmpresa (acceso total automático)
    """

    # ========== Relaciones ==========
    usuario = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='accesos_empresa',
        verbose_name='Usuario'
    )

    empresa = models.ForeignKey(
        'Empresa',
        on_delete=models.CASCADE,
        related_name='accesos_usuario',
        verbose_name='Empresa'
    )

    # ========== Rol y Permisos ==========
    rol = models.CharField(
        max_length=20,
        choices=RolEmpresa.choices,
        default=RolEmpresa.VISUALIZADOR,
        verbose_name='Rol en Empresa',
        help_text='Rol del usuario en esta empresa (además de permisos granulares)'
    )

    # ========== Estado ==========
    activo = models.BooleanField(
        default=True,
        verbose_name='Acceso Activo',
        help_text='Si está inactivo, el usuario no podrá acceder a esta empresa'
    )

    # ========== Metadata ==========
    fecha_acceso = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Acceso Otorgado'
    )

    asignado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='accesos_asignados',
        verbose_name='Asignado Por',
        help_text='Usuario (superadmin) que otorgó este acceso'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Última Actualización'
    )

    class Meta:
        verbose_name = 'Acceso a Empresa'
        verbose_name_plural = 'Accesos a Empresas'
        unique_together = [['usuario', 'empresa']]
        ordering = ['-fecha_acceso']
        indexes = [
            models.Index(fields=['usuario', 'activo'], name='idx_acceso_usuario'),
            models.Index(fields=['empresa', 'activo'], name='idx_acceso_empresa'),
        ]

    def __str__(self):
        estado = "✓" if self.activo else "✗"
        return f"{estado} {self.usuario.username} → {self.empresa.nombre_comercial} ({self.get_rol_display()})"

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Validar que la empresa esté activa
        if self.empresa and not self.empresa.activa:
            raise ValidationError({
                'empresa': 'No se puede asignar acceso a una empresa desactivada'
            })

        # Advertir si se asigna acceso a superusuario (redundante)
        if self.usuario and self.usuario.is_superuser:
            # No lanzar error, solo es informativo
            # Los superusers tienen acceso automático a todo
            pass

    def desactivar(self):
        """Desactiva el acceso (no elimina el registro)"""
        self.activo = False
        self.save()

    def activar(self):
        """Reactiva el acceso"""
        self.activo = True
        self.save()
