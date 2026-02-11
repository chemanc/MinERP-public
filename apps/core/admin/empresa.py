"""
Admin para el modelo Empresa

Solo accesible para superusuarios.
"""
from django.contrib import admin
from django import forms
from unfold.admin import ModelAdmin
from unfold.decorators import display
from apps.core.models import Empresa
from apps.core.widgets import ColorRadioSelect
from apps.autenticacion.admin_site import minerp_admin_site


class EmpresaAdminForm(forms.ModelForm):
    """Form personalizado para Empresa con widget de colores"""
    class Meta:
        model = Empresa
        fields = '__all__'
        widgets = {
            'color_principal': ColorRadioSelect(),
        }


class EmpresaAdmin(ModelAdmin):
    """
    Admin para gestión de empresas del sistema multi-tenant.

    SOLO SUPERUSUARIOS pueden acceder a este admin.
    """
    form = EmpresaAdminForm

    list_display = [
        'nombre_comercial',
        'ruc',
        'estado_badge',
        'total_usuarios_display',
        'color_indicator',
        'fecha_creacion',
    ]

    # Hacer que toda la fila sea clickable
    list_display_links = [
        'nombre_comercial',
        'ruc',
        'estado_badge',
        'total_usuarios_display',
        'color_indicator',
        'fecha_creacion',
    ]

    list_filter = [
        'activa',
        'fecha_creacion',
        'fecha_desactivacion',
    ]

    search_fields = [
        'nombre_comercial',
        'razon_social',
        'ruc',
    ]

    readonly_fields = [
        'fecha_creacion',
        'fecha_desactivacion',
        'created_at',
        'updated_at',
        'created_by',
    ]

    fieldsets = (
        ('Identificación', {
            'fields': ('nombre_comercial', 'razon_social', 'ruc')
        }),
        ('Branding', {
            'fields': ('logo', 'color_principal')
        }),
        ('Estado', {
            'fields': ('activa', 'fecha_desactivacion')
        }),
        ('Configuración Adicional', {
            'fields': ('configuracion',),
            'classes': ['collapse'],
        }),
        ('Metadata', {
            'fields': ('fecha_creacion', 'created_at', 'updated_at', 'created_by'),
            'classes': ['collapse'],
        }),
    )

    @display(description='Estado', label=True)
    def estado_badge(self, obj):
        """Muestra badge de estado activo/inactivo"""
        if obj.activa:
            return 'ACTIVA', 'success'
        return 'INACTIVA', 'danger'

    @admin.display(description='Usuarios')
    def total_usuarios_display(self, obj):
        """Muestra cantidad de usuarios con acceso"""
        total = obj.total_usuarios
        if total == 0:
            return '0 usuarios'
        return f'{total} usuario{"s" if total > 1 else ""}'

    @admin.display(description='Color')
    def color_indicator(self, obj):
        """Muestra indicador visual del color"""
        from django.utils.html import format_html
        return format_html(
            '<div style="width: 30px; height: 30px; background-color: {}; border: 2px solid #ccc; border-radius: 4px;"></div>',
            obj.color_principal
        )
    color_indicator.allow_tags = True

    def save_model(self, request, obj, form, change):
        """Auto-asignar created_by en creación"""
        if not change:
            obj.created_by = request.user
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
minerp_admin_site.register(Empresa, EmpresaAdmin)
