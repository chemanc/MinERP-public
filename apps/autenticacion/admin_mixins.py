"""
Mixins para ModelAdmin que implementan sistema de permisos granulares
"""

from apps.autenticacion.models import PerfilUsuario, PermisoModulo


class PermisoGranularAdminMixin:
    """
    Mixin para ModelAdmin que verifica permisos granulares en lugar de
    los permisos estándar de Django.

    Este mixin sobrescribe los métodos has_*_permission() para consultar
    el sistema de PermisoModulo en lugar de los permisos de Django.
    """

    def _get_permiso_modulo(self, request, action):
        """
        Obtiene el PermisoModulo correspondiente para el usuario y modelo actual.

        Args:
            request: HttpRequest
            action: str - 'ver', 'crear', 'editar', 'eliminar'

        Returns:
            bool: True si tiene permiso, False en caso contrario
        """
        # Superadmin tiene todos los permisos
        if request.user.is_superuser:
            return True

        # Verificar que tenga perfil
        try:
            perfil = request.user.perfil
        except (PerfilUsuario.DoesNotExist, AttributeError):
            return False

        # Obtener información del modelo actual
        model_name = self.model.__name__
        app_label = self.model._meta.app_label

        # Buscar el permiso
        try:
            permiso = PermisoModulo.objects.get(
                perfil=perfil,
                modulo=app_label,
                modelo=model_name
            )
        except PermisoModulo.DoesNotExist:
            return False

        # Retornar el campo correspondiente
        action_map = {
            'ver': permiso.puede_ver,
            'crear': permiso.puede_crear,
            'editar': permiso.puede_editar,
            'eliminar': permiso.puede_eliminar,
        }

        return action_map.get(action, False)

    def has_view_permission(self, request, obj=None):
        """Verifica si el usuario puede ver este modelo"""
        # Superadmin siempre puede ver
        if request.user.is_superuser:
            return True
        return self._get_permiso_modulo(request, 'ver')

    def has_add_permission(self, request):
        """Verifica si el usuario puede crear instancias de este modelo"""
        # Superadmin siempre puede crear
        if request.user.is_superuser:
            return True
        return self._get_permiso_modulo(request, 'crear')

    def has_change_permission(self, request, obj=None):
        """Verifica si el usuario puede editar este modelo"""
        # Superadmin siempre puede editar
        if request.user.is_superuser:
            return True
        return self._get_permiso_modulo(request, 'editar')

    def has_delete_permission(self, request, obj=None):
        """
        Verifica si el usuario puede eliminar este modelo.

        IMPORTANTE: Superusers siempre pueden eliminar, incluso objetos relacionados.
        """
        # Superadmin siempre puede eliminar (bypass completo para cascadas)
        if request.user.is_superuser:
            return True

        return self._get_permiso_modulo(request, 'eliminar')

    def has_module_permission(self, request):
        """
        Verifica si el usuario tiene algún permiso en este módulo.
        Solo necesita tener al menos el permiso de ver.
        """
        return self._get_permiso_modulo(request, 'ver')
