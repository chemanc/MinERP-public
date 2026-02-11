"""
Signals para automatizar gestión de perfiles y permisos
"""

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from apps.autenticacion.models import PerfilUsuario, PermisoModulo


@receiver(post_save, sender=User)
def crear_perfil_usuario(sender, instance, created, **kwargs):
    """Crea automáticamente un PerfilUsuario cuando se crea un User"""
    if created and not instance.is_superuser:
        # Solo crear perfil si no es superuser
        PerfilUsuario.objects.get_or_create(
            user=instance,
            defaults={'creado_por': instance}
        )


@receiver(post_save, sender=PerfilUsuario)
def aplicar_modo_solo_lectura(sender, instance, **kwargs):
    """Si se activa solo_lectura, actualizar todos los permisos"""
    if instance.solo_lectura:
        PermisoModulo.objects.filter(perfil=instance).update(
            puede_crear=False,
            puede_editar=False,
            puede_eliminar=False
        )
