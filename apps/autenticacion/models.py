"""
Modelos de Autenticación y Permisos de MinERP
"""

from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from apps.autenticacion.choices import ModuloSistema


class PerfilUsuario(models.Model):
    """Extensión del User con relación a Socio y modo Solo Lectura"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil')
    socio = models.OneToOneField('finanzas.Socio', on_delete=models.SET_NULL, null=True, blank=True, related_name='usuario')
    solo_lectura = models.BooleanField(default=False, help_text="Solo puede visualizar, no editar")
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    ultima_actualizacion = models.DateTimeField(auto_now=True)
    creado_por = models.ForeignKey(User, on_delete=models.PROTECT, related_name='usuarios_creados')
    created_at = models.DateTimeField(auto_now_add=True, editable=False)
    updated_at = models.DateTimeField(auto_now=True, editable=False)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='perfiles_audit', null=True, blank=True, editable=False)

    class Meta:
        verbose_name = 'Perfil de Usuario'
        verbose_name_plural = 'Perfiles de Usuarios'
        ordering = ['-fecha_creacion']

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username}"

    @property
    def tiene_permisos_asignados(self):
        return self.permisos.exists()


class PermisoModulo(models.Model):
    """Permisos CRUD granulares por modelo"""
    perfil = models.ForeignKey(PerfilUsuario, on_delete=models.CASCADE, related_name='permisos')
    modulo = models.CharField(max_length=50, choices=ModuloSistema.choices)
    modelo = models.CharField(max_length=100, help_text="Ej: Trabajador, Ingreso")
    puede_ver = models.BooleanField(default=False)
    puede_crear = models.BooleanField(default=False)
    puede_editar = models.BooleanField(default=False)
    puede_eliminar = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, editable=False)
    updated_at = models.DateTimeField(auto_now=True, editable=False)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='permisos_creados_audit', null=True, blank=True, editable=False)

    class Meta:
        verbose_name = 'Permiso de Módulo'
        verbose_name_plural = 'Permisos de Módulos'
        unique_together = ['perfil', 'modulo', 'modelo']
        ordering = ['modulo', 'modelo']

    def __str__(self):
        permisos = []
        if self.puede_ver: permisos.append('Ver')
        if self.puede_crear: permisos.append('Crear')
        if self.puede_editar: permisos.append('Editar')
        if self.puede_eliminar: permisos.append('Eliminar')
        return f"{self.perfil.user.username} → {self.modelo}: {', '.join(permisos) if permisos else 'Sin permisos'}"

    def clean(self):
        super().clean()
        if self.perfil.solo_lectura and (self.puede_crear or self.puede_editar or self.puede_eliminar):
            raise ValidationError('Usuarios en modo "Solo Lectura" solo pueden tener permiso de visualización')
        if not (self.puede_ver or self.puede_crear or self.puede_editar or self.puede_eliminar):
            raise ValidationError('Debe asignar al menos un permiso')
        if (self.puede_crear or self.puede_editar or self.puede_eliminar) and not self.puede_ver:
            raise ValidationError('Debe activar "Puede Ver" si desea otorgar permisos de escritura')
