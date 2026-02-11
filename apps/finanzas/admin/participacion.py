"""
Admin para Participaciones Registrales y No Registrales
"""
from unfold.admin import ModelAdmin
from apps.finanzas.models import ParticipacionRegistral, ParticipacionNoRegistral
from apps.core.admin_mixins import CompactFormMixin
from apps.core.mixins import EmpresaFilterMixin


class ParticipacionRegistralAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin simple para participaciones registrales"""
    list_display = ['socio', 'cantidad_acciones', 'fecha_inscripcion', 'numero_partida_registral', 'activa']
    list_filter = ['activa', 'fecha_inscripcion']
    search_fields = ['socio__nombres', 'socio__apellidos', 'numero_partida_registral']
    readonly_fields = ['created_by', 'created_at', 'updated_at']

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class ParticipacionNoRegistralAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin simple para participaciones no registrales"""
    list_display = ['socio', 'equipo', 'cantidad_acciones', 'fecha_asignacion', 'activa']
    list_filter = ['activa', 'equipo', 'fecha_asignacion']
    search_fields = ['socio__nombres', 'socio__apellidos', 'equipo__nombre']
    readonly_fields = ['created_by', 'created_at', 'updated_at']

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
