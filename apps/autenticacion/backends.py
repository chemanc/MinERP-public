"""
Backend de autenticación personalizado para permisos granulares
"""

from django.contrib.auth.backends import ModelBackend
from apps.autenticacion.models import PerfilUsuario, PermisoModulo


class PermisoGranularBackend(ModelBackend):
    """
    Backend que valida permisos granulares a nivel de modelo.

    Extiende ModelBackend de Django para mantener compatibilidad
    con el sistema de permisos estándar.

    Formato de permisos: "app_label.action_modelname"
    Ej: "personal.view_trabajador", "finanzas.add_ingreso"
    """

    def has_perm(self, user_obj, perm, obj=None):
        """
        Verifica si el usuario tiene un permiso específico.

        Args:
            user_obj: Usuario a verificar
            perm: Permiso en formato "app.action_model"
            obj: Objeto específico (no usado por ahora)

        Returns:
            bool: True si tiene permiso, False en caso contrario
        """
        # Usuario inactivo no tiene permisos
        if not user_obj or not user_obj.is_active:
            return False

        # Superadmin tiene todos los permisos
        if user_obj.is_superuser:
            return True

        # Verificar que tenga perfil
        try:
            perfil = user_obj.perfil
        except (PerfilUsuario.DoesNotExist, AttributeError):
            # Usuario sin perfil no tiene permisos personalizados
            return super().has_perm(user_obj, perm, obj)

        # Parsear el permiso
        try:
            app_label, codename = perm.split('.', 1)

            # El codename viene como "action_modelname"
            # Ej: "view_trabajador", "add_ingreso", "change_socio", "delete_pago"
            parts = codename.split('_', 1)
            if len(parts) != 2:
                return super().has_perm(user_obj, perm, obj)

            action, model_name = parts

            # Obtener el nombre real del modelo desde Django apps
            # model_name viene en lowercase (ej: "cuentabancaria")
            # Necesitamos el nombre de clase real (ej: "CuentaBancaria")
            from django.apps import apps
            try:
                model_class = apps.get_model(app_label, model_name)
                model_name_cap = model_class.__name__
            except LookupError:
                # Si no se encuentra el modelo, delegar al backend estándar
                return super().has_perm(user_obj, perm, obj)

        except (ValueError, AttributeError):
            # Si no se puede parsear, delegar al backend estándar
            return super().has_perm(user_obj, perm, obj)

        # Buscar el permiso en PermisoModulo
        try:
            permiso = PermisoModulo.objects.get(
                perfil=perfil,
                modulo=app_label,
                modelo=model_name_cap
            )
        except PermisoModulo.DoesNotExist:
            # No tiene permiso para este modelo
            return False
        except PermisoModulo.MultipleObjectsReturned:
            # No debería pasar por la unique_constraint, pero por si acaso
            permiso = PermisoModulo.objects.filter(
                perfil=perfil,
                modulo=app_label,
                modelo=model_name_cap
            ).first()

        # Mapear acción a campo del permiso
        action_map = {
            'view': permiso.puede_ver,
            'add': permiso.puede_crear,
            'change': permiso.puede_editar,
            'delete': permiso.puede_eliminar,
        }

        has_permission = action_map.get(action, False)

        # Si no encontró en nuestro sistema, delegar al backend estándar
        if action not in action_map:
            return super().has_perm(user_obj, perm, obj)

        return has_permission

    def has_module_perms(self, user_obj, app_label):
        """
        Verifica si el usuario tiene algún permiso en el módulo.

        Args:
            user_obj: Usuario a verificar
            app_label: Nombre del módulo (personal, finanzas, monetario)

        Returns:
            bool: True si tiene al menos un permiso en el módulo
        """
        # Usuario inactivo no tiene permisos
        if not user_obj or not user_obj.is_active:
            return False

        # Superadmin tiene acceso a todos los módulos
        if user_obj.is_superuser:
            return True

        # Verificar que tenga perfil
        try:
            perfil = user_obj.perfil
        except (PerfilUsuario.DoesNotExist, AttributeError):
            return super().has_module_perms(user_obj, app_label)

        # Verificar si tiene al menos un permiso en el módulo
        tiene_permisos = PermisoModulo.objects.filter(
            perfil=perfil,
            modulo=app_label
        ).exists()

        return tiene_permisos

    def get_user_permissions(self, user_obj, obj=None):
        """
        Retorna set de permisos que tiene el usuario.

        Returns:
            set: Conjunto de strings con permisos en formato "app.action_model"
        """
        if not user_obj or not user_obj.is_active:
            return set()

        if user_obj.is_superuser:
            return super().get_user_permissions(user_obj, obj)

        try:
            perfil = user_obj.perfil
        except (PerfilUsuario.DoesNotExist, AttributeError):
            return set()

        permisos = set()
        for permiso_modulo in PermisoModulo.objects.filter(perfil=perfil):
            modulo = permiso_modulo.modulo
            modelo = permiso_modulo.modelo.lower()

            if permiso_modulo.puede_ver:
                permisos.add(f"{modulo}.view_{modelo}")
            if permiso_modulo.puede_crear:
                permisos.add(f"{modulo}.add_{modelo}")
            if permiso_modulo.puede_editar:
                permisos.add(f"{modulo}.change_{modelo}")
            if permiso_modulo.puede_eliminar:
                permisos.add(f"{modulo}.delete_{modelo}")

        return permisos

    def get_all_permissions(self, user_obj, obj=None):
        """
        Retorna todos los permisos del usuario (user + group + custom).

        Returns:
            set: Conjunto de todos los permisos
        """
        if not user_obj or not user_obj.is_active:
            return set()

        if user_obj.is_superuser:
            return super().get_all_permissions(user_obj, obj)

        # Combinar permisos estándar de Django con nuestros permisos personalizados
        permisos_estandar = super().get_all_permissions(user_obj, obj)
        permisos_personalizados = self.get_user_permissions(user_obj, obj)

        return permisos_estandar | permisos_personalizados
