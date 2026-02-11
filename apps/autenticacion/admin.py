"""
Admin personalizado para gestión de usuarios y permisos
"""

from django.contrib import admin
from unfold.admin import ModelAdmin
from django.contrib.auth.models import User, Group
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin, GroupAdmin as BaseGroupAdmin
from apps.autenticacion.models import PerfilUsuario, PermisoModulo
from apps.autenticacion.forms import PerfilUsuarioChangeForm
from apps.autenticacion.admin_site import minerp_admin_site


class PerfilUsuarioAdmin(ModelAdmin):
    """Admin completo para gestión de usuarios con permisos"""
    list_display = ['get_username', 'get_nombre_completo', 'get_email', 'socio', 'solo_lectura', 'get_is_active', 'total_permisos', 'fecha_creacion']
    list_filter = ['solo_lectura', 'user__is_active', 'fecha_creacion', 'user__date_joined']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'user__email', 'socio__nombre']
    readonly_fields = ['fecha_creacion', 'ultima_actualizacion', 'creado_por']

    # Solo fieldsets para edición (no permitir creación)
    fieldsets = (
        ('Usuario de Django', {
            'fields': ('username', 'email', 'nombre_completo', 'is_active'),
            'description': 'Información del usuario de Django asociado. Para crear usuarios nuevos, use el módulo "Autenticación y autorización".'
        }),
        ('Configuración de Perfil', {
            'fields': ('socio', 'solo_lectura')
        }),
        ('Permisos Granulares', {
            'fields': ('permisos',),
            'description': 'Configure qué modelos puede ver/editar este usuario en cada módulo del sistema.'
        }),
        ('Auditoría', {
            'fields': ('creado_por', 'fecha_creacion', 'ultima_actualizacion'),
            'classes': ('collapse',)
        }),
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if not request.user.is_superuser:
            return qs.none()
        return qs

    def has_add_permission(self, request):
        # No permitir crear perfiles desde aquí
        # Los usuarios se crean desde el módulo estándar de Django,
        # y el signal crea automáticamente el perfil
        return False

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

    def get_form(self, request, obj=None, **kwargs):
        """Usar formulario de edición"""
        kwargs['form'] = PerfilUsuarioChangeForm
        return super().get_form(request, obj, **kwargs)

    def save_model(self, request, obj, form, change):
        """Guardar el modelo y procesar los permisos del widget"""
        # Guardar el perfil normalmente
        super().save_model(request, obj, form, change)

        # Procesar permisos desde request.POST
        from apps.autenticacion.choices import ModuloSistema, MODELOS_POR_MODULO
        from django.db import transaction

        with transaction.atomic():
            # Eliminar permisos existentes
            obj.permisos.all().delete()

            # Iterar por cada módulo y modelo para buscar en POST
            for modulo_key, modulo_label in ModuloSistema.choices:
                modelos = MODELOS_POR_MODULO.get(modulo_key, [])

                for modelo in modelos:
                    # Buscar checkboxes en request.POST
                    puede_ver = f"permisos_{modulo_key}_{modelo}_ver" in request.POST
                    puede_crear = f"permisos_{modulo_key}_{modelo}_crear" in request.POST
                    puede_editar = f"permisos_{modulo_key}_{modelo}_editar" in request.POST
                    puede_eliminar = f"permisos_{modulo_key}_{modelo}_eliminar" in request.POST

                    # Solo crear permiso si tiene al menos uno marcado
                    if puede_ver or puede_crear or puede_editar or puede_eliminar:
                        # Aplicar restricciones de solo_lectura
                        if obj.solo_lectura:
                            puede_crear = False
                            puede_editar = False
                            puede_eliminar = False
                            puede_ver = True

                        PermisoModulo.objects.create(
                            perfil=obj,
                            modulo=modulo_key,
                            modelo=modelo,
                            puede_ver=puede_ver,
                            puede_crear=puede_crear,
                            puede_editar=puede_editar,
                            puede_eliminar=puede_eliminar,
                        )

    # Display methods
    def get_username(self, obj):
        return obj.user.username
    get_username.short_description = 'Usuario'
    get_username.admin_order_field = 'user__username'

    def get_nombre_completo(self, obj):
        return obj.user.get_full_name() or '-'
    get_nombre_completo.short_description = 'Nombre Completo'

    def get_email(self, obj):
        return obj.user.email or '-'
    get_email.short_description = 'Email'

    def get_is_active(self, obj):
        return obj.user.is_active
    get_is_active.short_description = 'Activo'
    get_is_active.boolean = True

    def total_permisos(self, obj):
        return obj.permisos.count()
    total_permisos.short_description = 'Permisos Asignados'


class PermisoModuloAdmin(ModelAdmin):
    """Admin para gestionar permisos individuales (vista alternativa)"""
    list_display = ['perfil', 'modulo', 'modelo', 'puede_ver', 'puede_crear', 'puede_editar', 'puede_eliminar', 'nivel_acceso']
    list_filter = ['modulo', 'puede_ver', 'puede_crear', 'puede_editar', 'puede_eliminar']
    search_fields = ['perfil__user__username', 'modelo']
    ordering = ['perfil__user__username', 'modulo', 'modelo']

    fieldsets = (
        (None, {
            'fields': ('perfil', 'modulo', 'modelo')
        }),
        ('Permisos CRUD', {
            'fields': (('puede_ver', 'puede_crear'), ('puede_editar', 'puede_eliminar'))
        }),
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if not request.user.is_superuser:
            return qs.none()
        return qs

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

    def nivel_acceso(self, obj):
        """Mostrar nivel de acceso en list_display"""
        if obj.puede_ver and obj.puede_crear and obj.puede_editar and obj.puede_eliminar:
            return 'Full CRUD'
        elif obj.puede_ver and not (obj.puede_crear or obj.puede_editar or obj.puede_eliminar):
            return 'Solo Lectura'
        elif obj.puede_ver:
            return 'Parcial'
        return 'Sin acceso'
    nivel_acceso.short_description = 'Nivel de Acceso'


# ===== ADMINS PARA USER Y GROUP =====

class UserAdmin(BaseUserAdmin, ModelAdmin):
    """Admin de Usuario heredando de BaseUserAdmin para mantener funcionalidad estándar"""
    pass


class GroupAdmin(BaseGroupAdmin, ModelAdmin):
    """Admin de Grupo heredando de BaseGroupAdmin para mantener funcionalidad estándar"""
    pass


# Registrar en el custom admin site
minerp_admin_site.register(User, UserAdmin)
minerp_admin_site.register(Group, GroupAdmin)
minerp_admin_site.register(PerfilUsuario, PerfilUsuarioAdmin)
minerp_admin_site.register(PermisoModulo, PermisoModuloAdmin)
