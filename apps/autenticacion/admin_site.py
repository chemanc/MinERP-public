"""
Admin Site personalizado que filtra módulos/modelos según permisos del usuario
"""

from django.contrib import admin
from django.contrib.admin import sites
from unfold.sites import UnfoldAdminSite
from apps.autenticacion.models import PerfilUsuario, PermisoModulo
from apps.autenticacion.admin_mixins import PermisoGranularAdminMixin


class MinERPAdminSite(UnfoldAdminSite):
    """
    Admin Site personalizado para MinERP que filtra la visualización
    de apps y modelos según los permisos granulares del usuario.
    """
    site_header = 'MinERP - Administración'
    site_title = 'MinERP Admin'
    index_title = 'Panel de Administración'

    # Especificar explícitamente los templates correctos de Unfold
    login_template = 'admin/login.html'
    index_template = 'admin/index.html'

    def get_app_list(self, request, app_label=None):
        """
        Sobrescribe para mostrar solo módulos/modelos con permisos asignados.

        Para superadmin: muestra todo
        Para usuarios normales: filtra según PermisoModulo

        IMPORTANTE: Construimos el app_list manualmente para evitar que Django
        filtre por permisos estándar, ya que usamos nuestro sistema personalizado.
        """
        # Para superadmin, usar el método padre normal (respetando app_label)
        if request.user.is_superuser:
            return super().get_app_list(request, app_label)

        # Usuario sin perfil no ve nada
        try:
            perfil = request.user.perfil
        except (PerfilUsuario.DoesNotExist, AttributeError):
            return []

        # Obtener permisos del usuario (solo los que tiene puede_ver)
        permisos_usuario = PermisoModulo.objects.filter(
            perfil=perfil,
            puede_ver=True
        ).values_list('modulo', 'modelo')

        # Crear diccionario {modulo: [modelos]}
        modulos_permitidos = {}
        for modulo, modelo in permisos_usuario:
            if modulo not in modulos_permitidos:
                modulos_permitidos[modulo] = []
            modulos_permitidos[modulo].append(modelo)

        # Construir app_list manualmente desde _registry
        # sin depender de permisos de Django
        from django.apps import apps
        from django.urls import reverse, NoReverseMatch

        app_dict = {}

        # Iterar por todos los modelos registrados en este admin site
        for model, model_admin in self._registry.items():
            current_app_label = model._meta.app_label

            # Filtrar por app_label si se especificó
            if app_label is not None and current_app_label != app_label:
                continue

            # Solo incluir apps que el usuario tiene permisos
            if current_app_label not in modulos_permitidos:
                continue

            model_name = model.__name__

            # Solo incluir modelos que el usuario tiene permiso de ver
            if model_name not in modulos_permitidos[current_app_label]:
                continue

            # Construir info del modelo
            try:
                model_dict = {
                    'name': model._meta.verbose_name_plural.capitalize(),
                    'object_name': model_name,
                    'perms': {'add': True, 'change': True, 'delete': True, 'view': True},
                    'admin_url': reverse(
                        f'admin:{current_app_label}_{model._meta.model_name}_changelist',
                        current_app=self.name,
                    ),
                    'add_url': reverse(
                        f'admin:{current_app_label}_{model._meta.model_name}_add',
                        current_app=self.name,
                    ),
                }
            except NoReverseMatch:
                continue

            # Agrupar por app
            if current_app_label not in app_dict:
                app_config = apps.get_app_config(current_app_label)
                app_dict[current_app_label] = {
                    'name': app_config.verbose_name,
                    'app_label': current_app_label,
                    'app_url': reverse(
                        f'admin:app_list',
                        kwargs={'app_label': current_app_label},
                        current_app=self.name,
                    ),
                    'has_module_perms': True,
                    'models': [],
                }

            app_dict[current_app_label]['models'].append(model_dict)

        # Convertir dict a lista y ordenar
        app_list = list(app_dict.values())

        # Ordenar apps alfabéticamente
        app_list.sort(key=lambda x: x['name'].lower())

        # Ordenar modelos dentro de cada app
        for app in app_list:
            app['models'].sort(key=lambda x: x['name'])

        return app_list

    def has_permission(self, request):
        """
        Verifica si el usuario tiene permiso para acceder al admin.

        Superadmin: siempre True
        Usuario con perfil y al menos un permiso: True
        Usuario sin perfil o sin permisos: False
        """
        # Verificar que esté autenticado y activo
        if not request.user.is_authenticated or not request.user.is_active:
            return False

        # Superadmin tiene acceso total
        if request.user.is_superuser:
            return True

        # Usuario debe tener perfil y al menos un permiso
        try:
            perfil = request.user.perfil
            tiene_permisos = perfil.permisos.filter(puede_ver=True).exists()
            return tiene_permisos
        except (PerfilUsuario.DoesNotExist, AttributeError):
            return False

    def register(self, model_or_iterable, admin_class=None, **options):
        """
        Sobrescribe register() para inyectar automáticamente PermisoGranularAdminMixin.

        IMPORTANTE: Todos los ModelAdmin registrados en minerp_admin_site tendrán
        el mixin de permisos granulares inyectado automáticamente.

        Esto asegura que:
        1. Superusers tienen bypass completo (incluye eliminaciones en cascada)
        2. Usuarios normales se validan contra PermisoModulo
        """
        # Si no se proporciona admin_class, usar el ModelAdmin por defecto de Django
        if admin_class is None:
            admin_class = admin.ModelAdmin

        # Verificar si admin_class ya tiene el mixin
        # (para evitar duplicación si se hereda explícitamente)
        if not issubclass(admin_class, PermisoGranularAdminMixin):
            # Crear nueva clase que hereda del mixin + la clase original
            # El orden importa: mixin PRIMERO para que sus métodos tengan prioridad
            admin_class = type(
                f'{admin_class.__name__}WithPermissions',
                (PermisoGranularAdminMixin, admin_class),
                {}
            )

        # Llamar al register() padre con la clase modificada
        super().register(model_or_iterable, admin_class, **options)


# Instancia del admin site personalizado
minerp_admin_site = MinERPAdminSite(name='minerp_admin')
