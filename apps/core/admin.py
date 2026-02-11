"""
Configuración del Django Admin para el módulo Core
Incluye gestión de Empresas y Accesos de Empresa
"""
from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display
from django.utils.html import format_html

from .models import Empresa, AccesoEmpresa


class AccesoEmpresaInline(TabularInline):
    """Inline para gestionar accesos de empresa desde la vista de empresa"""
    model = AccesoEmpresa
    extra = 0
    fields = ('usuario', 'activo', 'created_at')
    readonly_fields = ('created_at',)
    autocomplete_fields = ['usuario']


class EmpresaAdmin(ModelAdmin):
    """Administración de Empresas"""
    list_display = ('nombre_comercial', 'razon_social', 'ruc', 'activa', 'get_usuarios_count', 'created_at')
    list_filter = ('activa', 'created_at')
    search_fields = ('nombre_comercial', 'razon_social', 'ruc')
    readonly_fields = ('created_at', 'updated_at', 'created_by')
    inlines = [AccesoEmpresaInline]

    fieldsets = (
        ('Información Básica', {
            'fields': (('nombre_comercial', 'razon_social'), ('ruc', 'activa'))
        }),
        ('Dirección y Contacto', {
            'fields': ('direccion', ('telefono', 'email'), 'website')
        }),
        ('Configuración Visual', {
            'fields': (('color_principal', 'color_secundario'), 'logo')
        }),
        ('Auditoría', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )

    @display(description="Usuarios")
    def get_usuarios_count(self, obj):
        """Muestra cantidad de usuarios con acceso"""
        count = obj.accesos.filter(activo=True).count()
        return f"{count} usuario(s)" if count else "Sin usuarios"

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class AccesoEmpresaAdmin(ModelAdmin):
    """Administración de Accesos a Empresas"""
    list_display = ('usuario', 'empresa', 'activo', 'created_at')
    list_filter = ('activo', 'empresa', 'created_at')
    search_fields = ('usuario__username', 'usuario__email', 'empresa__nombre_comercial')
    readonly_fields = ('created_at', 'updated_at', 'created_by')
    autocomplete_fields = ['usuario', 'empresa']

    fieldsets = (
        ('Asignación de Acceso', {
            'fields': (('usuario', 'empresa'), 'activo')
        }),
        ('Auditoría', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


# Registrar modelos en el custom admin site
from apps.autenticacion.admin_site import minerp_admin_site

minerp_admin_site.register(Empresa, EmpresaAdmin)
minerp_admin_site.register(AccesoEmpresa, AccesoEmpresaAdmin)
