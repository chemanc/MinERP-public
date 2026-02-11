"""
Admin para configuración del módulo
"""
from django.contrib import admin
from unfold.admin import ModelAdmin
from apps.operacion_minera.models import ConfiguracionSupervisores
from apps.core.admin_mixins import CompactFormMixin
from apps.core.mixins import EmpresaFilterMixin


class ConfiguracionSupervisoresAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para configuración de supervisores (singleton)"""

    list_display = [
        'max_frentes_display',
        'alerta_activa',
        'dias_anticipacion_alerta',
        'ultima_actualizacion',
    ]

    fieldsets = (
        ('Límites de Supervisión', {
            'fields': (
                'max_frentes_por_supervisor',
                'alerta_activa',
            ),
            'description': 'Configure el máximo de frentes que puede supervisar una persona'
        }),
        ('Alertas', {
            'fields': (
                'dias_anticipacion_alerta',
            ),
            'description': 'Días de anticipación para alertar cuando se exceda el máximo'
        }),
        ('Observaciones', {
            'fields': ('observaciones',),
        }),
        ('Metadatos', {
            'fields': (
                'fecha_creacion',
                'ultima_actualizacion',
            ),
            'classes': ('collapse',)
        }),
    )

    readonly_fields = [
        'fecha_creacion',
        'ultima_actualizacion',
    ]

    def max_frentes_display(self, obj):
        """Display para máximo de frentes"""
        if obj.max_frentes_por_supervisor:
            return f"{obj.max_frentes_por_supervisor} frentes/supervisor"
        return "Sin límite"
    max_frentes_display.short_description = 'Máximo de Frentes'

    def has_add_permission(self, request):
        """Solo permitir una instancia (singleton)"""
        return not ConfiguracionSupervisores.objects.exists()

    def has_delete_permission(self, request, obj=None):
        """No permitir eliminar la configuración"""
        return False
