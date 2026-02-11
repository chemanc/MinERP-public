"""
Admin para modelo OperacionDiaria
"""
from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.decorators import display
from django.utils.html import format_html
from import_export.admin import ExportMixin
from import_export import resources
from apps.operacion_minera.models import OperacionDiaria
from apps.core.admin_mixins import CompactFormMixin
from apps.core.mixins import EmpresaFilterMixin


class OperacionDiariaResource(resources.ModelResource):
    """Resource para exportación Excel de OperacionDiaria"""

    class Meta:
        model = OperacionDiaria
        fields = (
            'id', 'fecha', 'turno', 'cuadrilla__codigo', 'frente_trabajo__codigo',
            'veta__codigo', 'avance_metros_lineales', 'avance_metros_verticales',
            'toneladas_mineral', 'toneladas_desmonte', 'potencia_veta_metros',
            'ley_oro_gpt', 'ley_plata_gpt', 'ley_cobre_porcentaje',
            'ley_plomo_porcentaje', 'ley_zinc_porcentaje',
            'perforadora_utilizada', 'hubo_incidentes', 'observaciones'
        )
        export_order = fields


class OperacionDiariaAdmin(EmpresaFilterMixin, ExportMixin, ModelAdmin):
    """Admin para registro de operaciones diarias"""

    resource_class = OperacionDiariaResource

    list_display = [
        'fecha',
        'turno',
        'cuadrilla',
        'frente_trabajo',
        'veta_display',
        'avance_display',
        'produccion_display',
        'incidentes_display',
    ]

    list_filter = [
        'fecha',
        'turno',
        'cuadrilla',
        'frente_trabajo__labor',
        'veta',
        'hubo_incidentes',
    ]

    search_fields = [
        'cuadrilla__codigo',
        'cuadrilla__nombre',
        'frente_trabajo__codigo',
        'frente_trabajo__nombre',
        'veta__codigo',
        'veta__nombre',
    ]

    autocomplete_fields = [
        'cuadrilla',
        'frente_trabajo',
        'veta',
    ]

    readonly_fields = [
        'produccion_total',
        'ratio_mineral_desmonte_display',
        'rendimiento_avance_display',
        'valor_estimado_oro_display',
        'valor_estimado_plata_display',
        'fecha_registro',
        'ultima_actualizacion',
    ]

    fieldsets = (
        ('Identificación', {
            'fields': (
                'cuadrilla',
                'frente_trabajo',
                'veta',
                'fecha',
                'turno',
            ),
            'classes': ['tab'],
        }),
        ('Avance y Potencia', {
            'fields': (
                'avance_metros_lineales',
                'avance_metros_verticales',
                'potencia_veta_metros',
            ),
            'classes': ['tab'],
        }),
        ('Producción y Leyes Minerales', {
            'fields': (
                'toneladas_mineral',
                'toneladas_desmonte',
                'produccion_total',
                'ratio_mineral_desmonte_display',
                'rendimiento_avance_display',
                ('ley_oro_gpt', 'valor_estimado_oro_display'),
                ('ley_plata_gpt', 'valor_estimado_plata_display'),
                'ley_cobre_porcentaje',
                'ley_plomo_porcentaje',
                'ley_zinc_porcentaje',
            ),
            'classes': ['tab'],
        }),
        ('Maquinaria Utilizada', {
            'fields': (
                'perforadora_utilizada',
                'winche_utilizado',
                'locomotora_utilizada',
                'ventilador_utilizado',
            ),
            'classes': ['tab'],
        }),
        ('Observaciones e Incidentes', {
            'fields': (
                'hubo_incidentes',
                'descripcion_incidentes',
                'observaciones',
            ),
            'classes': ['tab'],
        }),
        ('Metadatos', {
            'fields': (
                'registrado_por',
                'fecha_registro',
                'ultima_actualizacion',
            ),
            'classes': ('collapse',)
        }),
    )

    date_hierarchy = 'fecha'

    actions = [
        'marcar_con_incidentes',
        'recalcular_potencia_vetas',
    ]

    def get_queryset(self, request):
        """Optimizar consultas"""
        qs = super().get_queryset(request)
        return qs.select_related(
            'cuadrilla',
            'frente_trabajo',
            'veta',
            'registrado_por',
        )

    def save_model(self, request, obj, form, change):
        """Auto-asignar usuario registrador"""
        if not obj.registrado_por:
            obj.registrado_por = request.user
        super().save_model(request, obj, form, change)

    def veta_display(self, obj):
        """Display de veta con indicador de crucero"""
        if obj.frente_trabajo and obj.frente_trabajo.tipo_frente == 'CRUCERO':
            return format_html('<span style="color: #999; font-style: italic;">CRUCERO</span>')
        if obj.veta:
            return obj.veta.codigo
        return '-'
    veta_display.short_description = 'Veta'

    def avance_display(self, obj):
        """Display de avance total"""
        lineal = obj.avance_metros_lineales or 0
        vertical = obj.avance_metros_verticales or 0

        if vertical > 0:
            return format_html(
                '<strong>{:.2f}m</strong> lineal | <strong>{:.2f}m</strong> vertical',
                lineal, vertical
            )
        return format_html('<strong>{:.2f}m</strong>', lineal)
    avance_display.short_description = 'Avance'

    def produccion_display(self, obj):
        """Display de producción con formato"""
        mineral = obj.toneladas_mineral or 0
        desmonte = obj.toneladas_desmonte or 0
        total = mineral + desmonte

        return format_html(
            '<span style="color: green; font-weight: bold;">{:.2f} TN</span> mineral | '
            '<span style="color: #999;">{:.2f} TN</span> desmonte | '
            '<strong>{:.2f} TN</strong> total',
            mineral, desmonte, total
        )
    produccion_display.short_description = 'Producción'

    @display(description="Incidentes", label=True)
    def incidentes_display(self, obj):
        """Indicador de incidentes con badge de Unfold"""
        if obj.hubo_incidentes:
            return '⚠ SÍ', 'danger'
        return '✓ No', 'success'

    def produccion_total(self, obj):
        """Total de toneladas"""
        return f"{obj.produccion_total:.2f} TN"
    produccion_total.short_description = 'Producción Total'

    def ratio_mineral_desmonte_display(self, obj):
        """Ratio mineral/desmonte"""
        ratio = obj.ratio_mineral_desmonte
        if ratio is not None:
            return f"{ratio:.2f} : 1"
        return '-'
    ratio_mineral_desmonte_display.short_description = 'Ratio Mineral/Desmonte'

    def rendimiento_avance_display(self, obj):
        """Rendimiento de avance"""
        rendimiento = obj.rendimiento_avance
        if rendimiento is not None:
            return f"{rendimiento:.4f} m/TN"
        return '-'
    rendimiento_avance_display.short_description = 'Rendimiento Avance'

    def valor_estimado_oro_display(self, obj):
        """Valor estimado del oro"""
        valor = obj.valor_estimado_oro
        if valor is not None:
            return f"{valor:.2f} g Au"
        return '-'
    valor_estimado_oro_display.short_description = 'Oro Total Estimado'

    def valor_estimado_plata_display(self, obj):
        """Valor estimado de la plata"""
        valor = obj.valor_estimado_plata
        if valor is not None:
            return f"{valor:.2f} g Ag"
        return '-'
    valor_estimado_plata_display.short_description = 'Plata Total Estimada'

    def marcar_con_incidentes(self, request, queryset):
        """Marca operaciones como con incidentes"""
        updated = queryset.update(hubo_incidentes=True)
        self.message_user(request, f'{updated} operación(es) marcada(s) con incidentes')
    marcar_con_incidentes.short_description = "Marcar como con incidentes"

    def recalcular_potencia_vetas(self, request, queryset):
        """Recalcula la potencia promedio de las vetas relacionadas"""
        vetas = set()
        for operacion in queryset:
            if operacion.veta:
                vetas.add(operacion.veta)

        for veta in vetas:
            veta.calcular_potencia_promedio()

        self.message_user(
            request,
            f'Potencia promedio recalculada para {len(vetas)} veta(s)'
        )
    recalcular_potencia_vetas.short_description = "Recalcular potencia promedio de vetas"
