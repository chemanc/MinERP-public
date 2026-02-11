"""
Admin para Configuración de la Empresa
"""
from unfold.admin import ModelAdmin
from apps.finanzas.models import ConfiguracionEmpresa
from apps.core.admin_mixins import CompactFormMixin
from apps.core.mixins import EmpresaFilterMixin


class ConfiguracionEmpresaAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para configuración de la empresa"""
    list_display = ['nombre_empresa', 'monto_multa_fijo', 'plazo_pago_cuotas_dias']
    readonly_fields = ['created_by', 'created_at', 'updated_at']

    fieldsets = (
        ('Información de la Empresa', {
            'fields': ('nombre_empresa',)
        }),
        ('Configuraciones Financieras', {
            'fields': ('monto_multa_fijo', 'plazo_pago_cuotas_dias'),
            'description': 'Parámetros configurables del sistema financiero'
        }),
        ('Auditoría', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def has_add_permission(self, request):
        """Solo permitir crear si no existe ya una configuración"""
        return not ConfiguracionEmpresa.objects.exists()

    def has_delete_permission(self, request, obj=None):
        """No permitir eliminar la configuración"""
        return False

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
