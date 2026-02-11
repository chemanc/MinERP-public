"""
Admin para el modelo Labor
"""
from django.contrib import admin
from unfold.admin import ModelAdmin
from apps.operacion_minera.models import Labor
from apps.core.admin_mixins import CompactFormMixin
from apps.core.mixins import EmpresaFilterMixin


class LaborAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para gestión de labores"""

    list_display = [
        'codigo',
        'nombre',
        'tipo_labor',
        'nivel_acceso_msnm',
        'estado',
        'fecha_apertura',
        'frentes_activos',
    ]

    list_filter = [
        'tipo_labor',
        'estado',
        'fecha_apertura',
    ]

    search_fields = [
        'codigo',
        'nombre',
        'observaciones',
    ]

    readonly_fields = [
        'fecha_creacion',
        'ultima_actualizacion',
        'frentes_activos',
    ]

    fieldsets = (
        ('Información Básica', {
            'fields': (('codigo', 'nombre', 'tipo_labor'),),
            'classes': ('compressed',)
        }),
        ('Ubicación', {
            'fields': (('nivel_acceso_msnm', 'coordenada_x', 'coordenada_y'),),
            'classes': ('compressed',)
        }),
        ('Estado y Fechas', {
            'fields': (('estado', 'fecha_apertura', 'fecha_cierre'),),
            'classes': ('compressed',)
        }),
        ('Información Adicional', {
            'fields': ('observaciones',),
            'classes': ('collapse',)
        }),
        ('Metadatos', {
            'fields': (
                'frentes_activos',
                'fecha_creacion',
                'ultima_actualizacion',
            ),
            'classes': ('collapse',)
        }),
    )

    actions = ['marcar_suspendida', 'marcar_cerrada']

    def marcar_suspendida(self, request, queryset):
        """Marca labores como suspendidas"""
        updated = queryset.update(estado='SUSPENDIDA')
        self.message_user(request, f'{updated} labor(es) marcada(s) como suspendida(s)')
    marcar_suspendida.short_description = "Marcar como Suspendida"

    def marcar_cerrada(self, request, queryset):
        """Marca labores como cerradas"""
        updated = queryset.update(estado='CERRADA')
        self.message_user(request, f'{updated} labor(es) marcada(s) como cerrada(s)')
    marcar_cerrada.short_description = "Marcar como Cerrada"
