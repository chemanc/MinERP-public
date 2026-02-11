"""
Admin para Egresos, Tipos de Egreso y Proveedores
"""
from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.filters.admin import (
    FieldTextFilter,
    RangeDateFilter,
    RangeNumericFilter,
    RelatedDropdownFilter,
    ChoicesDropdownFilter
)
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from apps.finanzas.models import Egreso, TipoEgreso, Proveedor, ProductoEgreso
from apps.core.admin_mixins import CompactFormMixin
from apps.core.mixins import EmpresaFilterMixin


class ProductoEgresoInline(TabularInline):
    """Inline para productos en Egreso"""
    model = ProductoEgreso
    extra = 1
    fields = [
        'producto_tipico', 'cantidad', 'precio_unitario',
        'subtotal_display', 'diferencia_precio', 'es_sobreprecio'
    ]
    readonly_fields = ['subtotal_display', 'diferencia_precio', 'es_sobreprecio']
    tab = True

    def subtotal_display(self, obj):
        """Subtotal calculado del producto"""
        if obj and obj.producto_tipico:
            subtotal = float(obj.subtotal)
            return format_html(
                '<span style="font-weight: bold;">S/ {:.2f}</span>',
                subtotal
            )
        return "S/ 0.00"
    subtotal_display.short_description = "Subtotal"


class TipoEgresoAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para Tipos de Egreso"""
    list_display = [
        'nombre', 'cuenta_predeterminada', 'requiere_autorizacion', 'activo'
    ]
    list_filter = ['requiere_autorizacion', 'activo', 'cuenta_predeterminada']
    search_fields = ['nombre', 'descripcion']
    readonly_fields = ['created_by', 'created_at', 'updated_at']

    fieldsets = (
        ('Información del Tipo', {
            'fields': ('nombre', 'descripcion', 'activo')
        }),
        ('Configuración Financiera', {
            'fields': ('cuenta_predeterminada', 'requiere_autorizacion')
        }),
        ('Auditoría', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class EgresoAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin expandido para Egresos con control tributario y productos"""
    list_display = [
        'fecha', 'tipo_egreso', 'monto_display', 'proveedor', 'tipo_documento',
        'es_documento_tributario', 'tiene_sobreprecios_display', 'cantidad_productos'
    ]
    list_filter = [
        ('fecha', RangeDateFilter),
        ('tipo_egreso', RelatedDropdownFilter),
        ('cuenta_origen', RelatedDropdownFilter),
        ('proveedor', RelatedDropdownFilter),
        ('tipo_documento', ChoicesDropdownFilter),
        ('autorizado_por', RelatedDropdownFilter),
        ('monto', RangeNumericFilter),
        ('descripcion', FieldTextFilter),
        ('documento_respaldo', FieldTextFilter),
        'es_documento_tributario',
    ]
    list_filter_submit = True
    search_fields = [
        'descripcion', 'proveedor__nombre', 'documento_respaldo',
        'productos_comprados__producto_tipico__nombre'
    ]
    date_hierarchy = 'fecha'
    readonly_fields = [
        'monto_display', 'validacion_saldo', 'total_productos_display',
        'tiene_sobreprecios_display', 'created_by', 'created_at', 'updated_at'
    ]

    fieldsets = (
        ('Identificación del Egreso', {
            'fields': ('tipo_egreso', 'fecha', 'monto', 'descripcion', 'proveedor'),
            'classes': ['tab'],
        }),
        ('Documentación Tributaria', {
            'fields': ('tipo_documento', 'documento_respaldo', 'es_documento_tributario', 'archivo_documento'),
            'description': 'Sistema expandido de control tributario',
            'classes': ['tab'],
        }),
        ('Control Financiero', {
            'fields': ('cuenta_origen', 'validacion_saldo', 'autorizado_por', 'periodo_personal_relacionado'),
            'description': 'Validaciones financieras y vinculación con nómina',
            'classes': ['tab'],
        }),
        ('Análisis de Productos', {
            'fields': ('total_productos_display', 'tiene_sobreprecios_display'),
            'description': 'Resumen de productos comprados',
            'classes': ['tab'],
        }),
        ('Auditoría', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    inlines = [ProductoEgresoInline]

    def monto_display(self, obj):
        """Monto con formato visual"""
        return format_html(
            '<span style="color: red; font-weight: bold;">S/ {}</span>',
            '{:.2f}'.format(float(obj.monto))
        )
    monto_display.short_description = "Monto"

    def validacion_saldo(self, obj):
        """Validación de saldo disponible"""
        if not obj.pk:
            return "Guardar primero para validar saldo"

        if obj.cuenta_origen:
            saldo = float(obj.cuenta_origen.saldo_actual)
            monto = float(obj.monto)

            if saldo >= monto:
                return format_html(
                    '<span style="color: green;">✅ SALDO SUFICIENTE (S/ {})</span>',
                    '{:.2f}'.format(saldo)
                )
            else:
                return format_html(
                    '<span style="color: red;">❌ SALDO INSUFICIENTE (S/ {}, faltan S/ {})</span>',
                    '{:.2f}'.format(saldo), '{:.2f}'.format(monto - saldo)
                )
        return "Sin cuenta asignada"
    validacion_saldo.short_description = "Estado del Saldo"

    def total_productos_display(self, obj):
        """Total calculado de productos vs monto del egreso"""
        if not obj.pk:
            return "Guardar primero para ver productos"

        total_productos = float(obj.total_productos)
        monto_egreso = float(obj.monto)
        diferencia = monto_egreso - total_productos

        if abs(diferencia) < 0.01:  # Prácticamente igual
            return format_html(
                '<span style="color: green;">S/ {} ✅ Coincide</span>',
                '{:.2f}'.format(total_productos)
            )
        elif diferencia > 0:
            return format_html(
                '<span style="color: orange;">S/ {} (Diferencia: +S/ {})</span>',
                '{:.2f}'.format(total_productos), '{:.2f}'.format(diferencia)
            )
        else:
            return format_html(
                '<span style="color: red;">S/ {} (Exceso: S/ {})</span>',
                '{:.2f}'.format(total_productos), '{:.2f}'.format(abs(diferencia))
            )
    total_productos_display.short_description = "Total Productos"

    def tiene_sobreprecios_display(self, obj):
        """Indicador visual de sobreprecios"""
        if not obj.pk:
            return "-"

        if obj.tiene_sobreprecios:
            return format_html(
                '<span style="color: red; font-weight: bold;">⚠️ SÍ</span>'
            )
        else:
            return format_html(
                '<span style="color: green;">✅ No</span>'
            )
    tiene_sobreprecios_display.short_description = "Sobreprecios"

    def save_model(self, request, obj, form, change):
        """Validaciones antes de guardar egreso"""
        if not change:
            obj.created_by = request.user

        # Validar saldo suficiente antes de crear egreso
        if obj.cuenta_origen and not obj.cuenta_origen.validar_saldo_para_egreso(obj.monto):
            from django.contrib import messages
            messages.error(
                request,
                f'Error: La cuenta {obj.cuenta_origen.nombre} no tiene saldo suficiente. '
                f'Saldo actual: S/ {obj.cuenta_origen.saldo_actual:.2f}, '
                f'Monto requerido: S/ {obj.monto:.2f}'
            )
            return

        # Asignar autorizado_por si no está asignado
        if not obj.autorizado_por:
            obj.autorizado_por = request.user

        super().save_model(request, obj, form, change)

    def get_queryset(self, request):
        """Optimizar consultas con select_related"""
        return super().get_queryset(request).select_related(
            'tipo_egreso', 'cuenta_origen', 'autorizado_por', 'created_by', 'proveedor'
        )


class ProveedorAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para Proveedores con análisis de compras"""
    list_display = [
        'nombre', 'es_mejor_proveedor', 'total_compras_display',
        'telefono', 'activo'
    ]
    list_filter = ['es_mejor_proveedor', 'activo']
    search_fields = ['nombre', 'ruc', 'telefono', 'email']
    readonly_fields = [
        'total_compras_display', 'productos_frecuentes_display',
        'created_by', 'created_at', 'updated_at'
    ]

    fieldsets = (
        ('Información del Proveedor', {
            'fields': ('nombre', 'ruc', 'telefono', 'email', 'direccion')
        }),
        ('Estado y Calificación', {
            'fields': ('es_mejor_proveedor', 'activo', 'observaciones')
        }),
        ('Análisis de Compras', {
            'fields': ('total_compras_display', 'productos_frecuentes_display'),
            'classes': ('collapse',)
        }),
        ('Auditoría', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def total_compras_display(self, obj):
        """Total de compras con formato"""
        if not obj.pk:
            return "S/ 0.00"

        total = float(obj.total_compras)
        return format_html(
            '<span style="font-weight: bold;">S/ {}</span>',
            '{:.2f}'.format(total)
        )
    total_compras_display.short_description = "Total Comprado"

    def productos_frecuentes_display(self, obj):
        """Productos que más se compran de este proveedor"""
        if not obj.pk:
            return "Guardar para ver productos"

        productos = obj.productos_frecuentes[:3]
        if not productos:
            return "Sin productos registrados"

        html = '<ul style="margin: 0; padding-left: 20px;">'
        for producto in productos:
            html += f'<li>{producto["producto_tipico__nombre"]} ({producto["cantidad_compras"]} compras)</li>'
        html += '</ul>'

        return mark_safe(html)
    productos_frecuentes_display.short_description = "Productos Frecuentes"

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
