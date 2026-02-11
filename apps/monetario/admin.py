"""
Admin del Sistema Monetario de MinERP

Interface administrativa para gestión de monedas múltiples y tipos de cambio.
Diseñado para soportar transacciones en Soles, Dólares y monedas internacionales.
"""

from django.contrib import admin
from unfold.admin import ModelAdmin
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from datetime import date
from .models import Moneda, TipoCambio, MonedaConfiguracion, CasaCambio, TransaccionCambio
from apps.core.admin_mixins import CompactFormMixin
from apps.core.mixins import EmpresaFilterMixin


class MonedaAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para gestión de monedas múltiples con autocompletado"""

    list_display = ['codigo', 'pais', 'nombre', 'simbolo', 'moneda_base_display', 'referencia_display', 'activa', 'decimales']
    list_filter = ['es_moneda_base', 'activa', 'decimales', 'pais']
    search_fields = ['codigo', 'nombre', 'simbolo', 'pais']
    list_editable = ['activa']
    readonly_fields = ['pais', 'nombre', 'simbolo', 'decimales', 'created_by', 'created_at', 'updated_at']

    fieldsets = [
        ('Selección de Moneda', {
            'fields': ['codigo'],
            'description': 'Seleccione el código de moneda. Los demás campos se completarán automáticamente.'
        }),
        ('Información Automática', {
            'fields': ['pais', 'nombre', 'simbolo', 'decimales'],
            'classes': ['collapse'],
            'description': 'Esta información se completa automáticamente basada en el código seleccionado.'
        }),
        ('Configuración', {
            'fields': ['es_moneda_base', 'activa']
        }),
        ('Auditoría', {
            'fields': ['created_by', 'created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]

    def moneda_base_display(self, obj):
        """Mostrar indicador visual de moneda base"""
        if obj.es_moneda_base:
            return format_html(
                '<span style="color: green; font-weight: bold;">🏠 BASE</span>'
            )
        return format_html('<span style="color: gray;">-</span>')

    moneda_base_display.short_description = 'Moneda Base'
    moneda_base_display.admin_order_field = 'es_moneda_base'

    def referencia_display(self, obj):
        """Mostrar indicador de moneda de referencia (USD)"""
        if obj.codigo == 'USD':
            return format_html(
                '<span style="color: blue; font-weight: bold;">📊 REF</span>'
            )
        return format_html('<span style="color: gray;">-</span>')

    referencia_display.short_description = 'Referencia'
    referencia_display.admin_order_field = 'codigo'

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class TipoCambioAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para tipos de cambio con análisis de tasas"""

    list_display = ['par_monedas', 'fecha', 'tasa_compra', 'tasa_venta', 'margen_display', 'fuente', 'created_at']
    list_filter = ['fuente', 'fecha', 'moneda_origen', 'moneda_destino']
    search_fields = ['moneda_origen__codigo', 'moneda_destino__codigo', 'observaciones']
    date_hierarchy = 'fecha'
    ordering = ['-fecha', 'moneda_origen', 'moneda_destino']
    readonly_fields = ['tasa_promedio_display', 'margen_cambio_display', 'created_by', 'created_at', 'updated_at']

    fieldsets = [
        ('Configuración Básica', {
            'fields': ['fuente', 'fecha'],
            'description': 'La fuente determina si las tasas son manuales o automáticas'
        }),
        ('Monedas', {
            'fields': ['moneda_origen', 'moneda_destino'],
            'description': 'USD → PEN por defecto (moneda referencia → moneda base)'
        }),
        ('Tasas de Cambio', {
            'fields': ['tasa_compra', 'tasa_venta', 'tasa_promedio_display', 'margen_cambio_display'],
            'description': 'Para MANUAL: Obligatorias. Para REFERENCIAL/SUNAT: Se obtienen automáticamente'
        }),
        ('Observaciones', {
            'fields': ['observaciones']
        }),
        ('Auditoría', {
            'fields': ['created_by', 'created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]

    def par_monedas(self, obj):
        """Mostrar par de monedas de forma visual"""
        return format_html(
            '<strong>{}</strong> → <strong>{}</strong>',
            obj.moneda_origen.codigo,
            obj.moneda_destino.codigo
        )

    par_monedas.short_description = 'Par de Monedas'

    def margen_display(self, obj):
        """Mostrar margen con colores según el valor"""
        if obj.margen_cambio is None:
            return format_html('<span style="color: gray;">-</span>')

        margen_val = float(obj.margen_cambio)
        if margen_val > 0.01:  # Margen alto
            color = 'red'
        elif margen_val > 0.005:  # Margen medio
            color = 'orange'
        else:  # Margen bajo
            color = 'green'

        # Formatear el valor como string primero para evitar problemas con SafeString
        margen_str = f"{margen_val:.4f}"
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color, margen_str
        )

    margen_display.short_description = 'Margen'
    margen_display.admin_order_field = 'tasa_venta'

    def tasa_promedio_display(self, obj):
        """Mostrar tasa promedio calculada"""
        if obj.pk and obj.tasa_promedio is not None:
            tasa_str = f"{float(obj.tasa_promedio):.6f}"
            return format_html(
                '<strong>{}</strong>',
                tasa_str
            )
        return '-'

    tasa_promedio_display.short_description = 'Tasa Promedio'

    def margen_cambio_display(self, obj):
        """Mostrar margen de cambio calculado"""
        if obj.pk and obj.margen_cambio is not None:
            margen_str = f"{float(obj.margen_cambio):.6f}"
            return format_html(
                '<span style="color: blue;">{}</span>',
                margen_str
            )
        return '-'

    margen_cambio_display.short_description = 'Margen de Cambio'

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class MonedaConfiguracionAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para configuración del sistema monetario (Singleton)"""

    list_display = ['version', 'mostrar_simbolo_antes', 'separador_miles', 'separador_decimal', 'precision_calculos']
    readonly_fields = ['version', 'created_by', 'created_at', 'updated_at']

    fieldsets = [
        ('Configuración de Visualización', {
            'fields': ['mostrar_simbolo_antes', 'separador_miles', 'separador_decimal']
        }),
        ('Configuración de Cálculos', {
            'fields': ['precision_calculos', 'redondeo_final']
        }),
        ('Información del Sistema', {
            'fields': ['version', 'created_by', 'created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]

    def has_add_permission(self, request):
        """Solo permitir una configuración"""
        return not MonedaConfiguracion.objects.exists()

    def has_delete_permission(self, request, obj=None):
        """No permitir eliminar la configuración"""
        return False

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class CasaCambioAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para gestión de casas de cambio"""

    list_display = ['nombre', 'tipo_casa_display', 'es_confiable', 'activa', 'telefono', 'created_at']
    list_filter = ['tipo_casa', 'es_confiable', 'activa']
    search_fields = ['nombre', 'telefono', 'direccion']
    list_editable = ['es_confiable', 'activa']
    readonly_fields = ['created_by', 'created_at', 'updated_at']

    fieldsets = [
        ('Información Básica', {
            'fields': ['nombre', 'tipo_casa']
        }),
        ('Información de Contacto', {
            'fields': ['telefono', 'direccion', 'sitio_web']
        }),
        ('Control y Estado', {
            'fields': ['activa', 'es_confiable']
        }),
        ('Observaciones', {
            'fields': ['observaciones']
        }),
        ('Auditoría', {
            'fields': ['created_by', 'created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]

    def tipo_casa_display(self, obj):
        """Mostrar tipo de casa con iconos"""
        icons = {
            'ONLINE': '🌐',
            'FISICA': '🏢',
            'PARALELA': '🤝'
        }
        icon = icons.get(obj.tipo_casa, '❓')
        return format_html('{} {}', icon, obj.get_tipo_casa_display())

    tipo_casa_display.short_description = 'Tipo'
    tipo_casa_display.admin_order_field = 'tipo_casa'

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class TransaccionCambioAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para transacciones de cambio con análisis comparativo"""

    list_display = ['fecha_transaccion', 'resumen_corto', 'tipo_transaccion_display', 'casa_cambio',
                    'tipo_cambio_aplicado', 'diferencia_display', 'created_by']
    list_filter = ['casa_cambio__tipo_casa', 'fecha_transaccion', 'casa_cambio', 'moneda_entregada', 'moneda_recibida']
    search_fields = ['numero_comprobante', 'observaciones', 'ubicacion_cambio', 'casa_cambio__nombre']
    date_hierarchy = 'fecha_transaccion'
    ordering = ['-fecha_transaccion']
    readonly_fields = ['tipo_cambio_aplicado', 'diferencia_referencial_display', 'resumen_transaccion_display',
                       'created_by', 'created_at', 'updated_at']

    fieldsets = [
        ('Información Básica', {
            'fields': ['fecha_transaccion', 'casa_cambio']
        }),
        ('Monedas y Montos', {
            'fields': [('moneda_entregada', 'monto_entregado'),
                       ('moneda_recibida', 'monto_recibido'),
                       'tipo_cambio_aplicado'],
            'description': 'El tipo de cambio se calcula automáticamente: monto_recibido ÷ monto_entregado'
        }),
        ('Comprobantes', {
            'fields': ['numero_comprobante', 'archivo_comprobante']
        }),
        ('Información Adicional', {
            'fields': ['ubicacion_cambio', 'observaciones']
        }),
        ('Análisis Comparativo', {
            'fields': ['diferencia_referencial_display', 'resumen_transaccion_display'],
            'classes': ['collapse']
        }),
        ('Auditoría', {
            'fields': ['created_by', 'created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]

    def resumen_corto(self, obj):
        """Resumen corto de la transacción"""
        return f"{obj.monto_entregado} {obj.moneda_entregada.codigo} → {obj.monto_recibido} {obj.moneda_recibida.codigo}"

    resumen_corto.short_description = 'Transacción'

    def tipo_transaccion_display(self, obj):
        """Mostrar tipo de transacción inferido con iconos"""
        if obj.tipo_transaccion_inferido == 'CASA_CAMBIO':
            return format_html('<span style="color: green;">🏢 Casa de Cambio</span>')
        else:
            return format_html('<span style="color: orange;">🤝 Paralelo</span>')

    tipo_transaccion_display.short_description = 'Tipo (inferido)'
    tipo_transaccion_display.admin_order_field = 'casa_cambio__tipo_casa'

    def diferencia_display(self, obj):
        """Mostrar diferencia con tipo de cambio referencial"""
        diferencia_info = obj.diferencia_tipo_cambio_referencial
        if not diferencia_info:
            return format_html('<span style="color: gray;">Sin referencia</span>')

        porcentaje = diferencia_info['diferencia_porcentual']
        if diferencia_info['es_mejor']:
            color = 'green'
            simbolo = '↗'
        else:
            color = 'red'
            simbolo = '↘'

        return format_html(
            '<span style="color: {};">{} {:.2f}%</span>',
            color, simbolo, abs(porcentaje)
        )

    diferencia_display.short_description = 'vs Referencial'

    def diferencia_referencial_display(self, obj):
        """Análisis detallado de diferencia con referencial"""
        if not obj.pk:
            return "Guarde primero para ver análisis comparativo"

        diferencia_info = obj.diferencia_tipo_cambio_referencial
        if not diferencia_info:
            return format_html('<span style="color: gray;">No hay tipo de cambio referencial para esta fecha</span>')

        porcentaje = diferencia_info['diferencia_porcentual']
        absoluta = diferencia_info['diferencia_absoluta']

        if diferencia_info['es_mejor']:
            color = 'green'
            mensaje = 'MEJOR tipo de cambio que el referencial'
        else:
            color = 'red'
            mensaje = 'PEOR tipo de cambio que el referencial'

        return format_html(
            '<div style="padding: 10px; border: 1px solid {}; background: rgba({}, 0.1);">'
            '<strong>Análisis Comparativo:</strong><br>'
            '<span style="color: {};">🔍 {} ({:.2f}%)</span><br>'
            'Diferencia absoluta: {:.6f}<br>'
            'Su tipo de cambio: {:.6f}'
            '</div>',
            color, '0,128,0' if diferencia_info['es_mejor'] else '255,0,0',
            color, mensaje, porcentaje, absoluta, float(obj.tipo_cambio_aplicado)
        )

    diferencia_referencial_display.short_description = 'Análisis vs Referencial'

    def resumen_transaccion_display(self, obj):
        """Resumen completo de la transacción"""
        if not obj.pk:
            return "Guarde primero para ver resumen"

        return format_html(
            '<div style="padding: 10px; background: #f8f9fa; border-radius: 5px;">'
            '<strong>📋 Resumen:</strong><br>'
            '{}'
            '</div>',
            obj.resumen_transaccion
        )

    resumen_transaccion_display.short_description = 'Resumen Detallado'

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


# Registrar todos los modelos en el custom admin site
from apps.autenticacion.admin_site import minerp_admin_site

minerp_admin_site.register(Moneda, MonedaAdmin)
minerp_admin_site.register(TipoCambio, TipoCambioAdmin)
minerp_admin_site.register(MonedaConfiguracion, MonedaConfiguracionAdmin)
minerp_admin_site.register(CasaCambio, CasaCambioAdmin)
minerp_admin_site.register(TransaccionCambio, TransaccionCambioAdmin)