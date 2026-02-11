"""
Admin para el modelo AccesoEmpresa

Gestión de accesos de usuarios a empresas.
Solo accesible para superusuarios.
"""
from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.decorators import display
from unfold.contrib.filters.admin import RelatedDropdownFilter, ChoicesDropdownFilter
from apps.core.models import AccesoEmpresa
from apps.autenticacion.admin_site import minerp_admin_site


class AccesoEmpresaAdmin(ModelAdmin):
    """
    Admin para gestión de accesos de usuarios a empresas.

    SOLO SUPERUSUARIOS pueden acceder a este admin.
    """

    list_display = [
        'usuario',
        'empresa',
        'rol_badge',
        'estado_badge',
        'fecha_acceso',
        'asignado_por',
    ]

    # Hacer que toda la fila sea clickable
    list_display_links = [
        'usuario',
        'empresa',
        'rol_badge',
        'estado_badge',
        'fecha_acceso',
        'asignado_por',
    ]

    list_filter = [
        ('usuario', RelatedDropdownFilter),
        ('empresa', RelatedDropdownFilter),
        ('rol', ChoicesDropdownFilter),
        'activo',
        'fecha_acceso',
    ]
    list_filter_submit = True

    search_fields = [
        'usuario__username',
        'usuario__first_name',
        'usuario__last_name',
        'empresa__nombre_comercial',
        'empresa__ruc',
    ]

    readonly_fields = [
        'fecha_acceso',
        'created_at',
        'updated_at',
    ]

    autocomplete_fields = [
        'usuario',
        'empresa',
    ]

    fieldsets = (
        ('Acceso', {
            'fields': ('usuario', 'empresa', 'rol', 'activo')
        }),
        ('Metadata', {
            'fields': ('fecha_acceso', 'asignado_por', 'created_at', 'updated_at'),
            'classes': ['collapse'],
        }),
    )

    @display(description='Rol', label=True)
    def rol_badge(self, obj):
        """Muestra badge del rol"""
        color_map = {
            'ADMINISTRADOR': 'danger',  # Rojo
            'SUPERVISOR': 'warning',     # Naranja
            'VISUALIZADOR': 'info',      # Azul
        }
        return obj.get_rol_display(), color_map.get(obj.rol, 'default')

    @display(description='Estado', label=True)
    def estado_badge(self, obj):
        """Muestra badge de estado activo/inactivo"""
        if obj.activo:
            return '✓ ACTIVO', 'success'
        return '✗ INACTIVO', 'danger'

    def save_model(self, request, obj, form, change):
        """Auto-asignar asignado_por en creación"""
        if not change:
            obj.asignado_por = request.user
        super().save_model(request, obj, form, change)

    def has_module_permission(self, request):
        """Solo superusuarios pueden ver este módulo"""
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        """Solo superusuarios pueden ver"""
        return request.user.is_superuser

    def has_add_permission(self, request):
        """Solo superusuarios pueden crear"""
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        """Solo superusuarios pueden editar"""
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        """Solo superusuarios pueden eliminar"""
        return request.user.is_superuser


# Registrar en el admin site personalizado
minerp_admin_site.register(AccesoEmpresa, AccesoEmpresaAdmin)
