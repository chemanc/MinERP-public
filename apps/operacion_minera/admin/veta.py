"""
Admin para el modelo Veta
"""
from django.contrib import admin
from unfold.admin import ModelAdmin
from apps.operacion_minera.models import Veta
from apps.core.admin_mixins import CompactFormMixin
from apps.core.mixins import EmpresaFilterMixin


class VetaAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para gestión de vetas"""

    list_display = [
        'codigo',
        'nombre',
        'potencia_promedio',
        'estado',
        'fecha_descubrimiento',
        'frentes_activos',
    ]

    list_filter = [
        'estado',
        'fecha_descubrimiento',
    ]

    search_fields = [
        'codigo',
        'nombre',
        'descripcion',
    ]

    readonly_fields = [
        'potencia_promedio',
        'fecha_creacion',
        'ultima_actualizacion',
        'frentes_activos',
        'avance_total_metros',
        'total_produccion_mineral',
    ]

    fieldsets = (
        ('Información Básica', {
            'fields': (('codigo', 'nombre'), 'descripcion'),
            'classes': ('compressed',)
        }),
        ('Datos Técnicos', {
            'fields': ('potencia_promedio',),
            'description': 'La potencia promedio se calcula automáticamente desde las operaciones diarias'
        }),
        ('Estado y Fechas', {
            'fields': (('estado', 'fecha_descubrimiento'),),
            'classes': ('compressed',)
        }),
        ('Estadísticas', {
            'fields': (
                'frentes_activos',
                'avance_total_metros',
                'total_produccion_mineral',
            ),
            'classes': ('collapse',)
        }),
        ('Metadatos', {
            'fields': (
                'fecha_creacion',
                'ultima_actualizacion',
            ),
            'classes': ('collapse',)
        }),
    )

    actions = ['calcular_potencia_promedio', 'marcar_activa', 'marcar_agotada']

    def calcular_potencia_promedio(self, request, queryset):
        """Recalcula la potencia promedio desde operaciones"""
        for veta in queryset:
            veta.calcular_potencia_promedio()
        self.message_user(request, f'Potencia promedio recalculada para {queryset.count()} veta(s)')
    calcular_potencia_promedio.short_description = "Recalcular Potencia Promedio"

    def marcar_activa(self, request, queryset):
        """Marca vetas como activas"""
        updated = queryset.update(estado='ACTIVA')
        self.message_user(request, f'{updated} veta(s) marcada(s) como activa(s)')
    marcar_activa.short_description = "Marcar como Activa"

    def marcar_agotada(self, request, queryset):
        """Marca vetas como agotadas"""
        updated = queryset.update(estado='AGOTADA')
        self.message_user(request, f'{updated} veta(s) marcada(s) como agotada(s)')
    marcar_agotada.short_description = "Marcar como Agotada"
