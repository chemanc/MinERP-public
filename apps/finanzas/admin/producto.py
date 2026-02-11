"""
Admin para Productos Típicos y Productos en Egresos
"""
from unfold.admin import ModelAdmin
from unfold.contrib.filters.admin import (
    FieldTextFilter,
    RangeDateFilter,
    RangeNumericFilter,
    ChoicesDropdownFilter
)
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from apps.finanzas.models import ProductoTipico, ProductoEgreso
from apps.core.admin_mixins import CompactFormMixin
from apps.core.mixins import EmpresaFilterMixin


class ProductoTipicoAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para Productos Típicos con análisis de precios"""
    list_display = [
        'nombre', 'categoria', 'unidad_medida', 'precio_referencial',
        'ultimo_precio_display', 'es_critico', 'activo'
    ]
    list_filter = [
        ('nombre', FieldTextFilter),
        ('categoria', ChoicesDropdownFilter),
        ('precio_referencial', RangeNumericFilter),
        ('precio_maximo', RangeNumericFilter),
        'es_critico',
        'activo',
    ]
    list_filter_submit = True
    search_fields = ['nombre', 'descripcion', 'categoria']
    readonly_fields = [
        'precio_promedio_real', 'ultimo_precio_display', 'proveedores_frecuentes_display',
        'created_by', 'created_at', 'updated_at'
    ]

    fieldsets = (
        ('Información del Producto', {
            'fields': ('nombre', 'descripcion', 'categoria', 'unidad_medida')
        }),
        ('Control de Precios', {
            'fields': ('precio_referencial', 'precio_maximo', 'precio_promedio_real', 'ultimo_precio_display')
        }),
        ('Estado del Producto', {
            'fields': ('es_critico', 'activo')
        }),
        ('Análisis de Compras', {
            'fields': ('proveedores_frecuentes_display',),
            'classes': ('collapse',)
        }),
        ('Auditoría', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def ultimo_precio_display(self, obj):
        """Último precio de compra"""
        if not obj.pk:
            return "-"

        ultimo_precio = obj.ultimo_precio_compra
        if ultimo_precio:
            return format_html(
                '<span style="font-weight: bold;">S/ {}</span>',
                '{:.2f}'.format(float(ultimo_precio))
            )
        return "Sin compras registradas"
    ultimo_precio_display.short_description = "Último Precio"

    def proveedores_frecuentes_display(self, obj):
        """Proveedores que más venden este producto"""
        if not obj.pk:
            return "Guardar para ver proveedores"

        proveedores = obj.proveedores_frecuentes[:3]
        if not proveedores:
            return "Sin proveedores registrados"

        html = '<ul style="margin: 0; padding-left: 20px;">'
        for proveedor in proveedores:
            html += f'<li>{proveedor["egreso__proveedor__nombre"]} ({proveedor["cantidad_compras"]} compras)</li>'
        html += '</ul>'

        return mark_safe(html)
    proveedores_frecuentes_display.short_description = "Proveedores Frecuentes"

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class ProductoEgresoAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para Productos en Egresos con análisis de sobreprecio"""
    list_display = [
        'egreso', 'producto_tipico', 'cantidad', 'precio_unitario',
        'subtotal', 'es_sobreprecio', 'diferencia_precio'
    ]
    list_filter = [
        ('cantidad', RangeNumericFilter),
        ('precio_unitario', RangeNumericFilter),
        'es_sobreprecio',
        ('producto_tipico__categoria', ChoicesDropdownFilter),
        ('egreso__fecha', RangeDateFilter),
    ]
    list_filter_submit = True
    search_fields = [
        'producto_tipico__nombre', 'egreso__descripcion',
        'egreso__proveedor__nombre'
    ]
    readonly_fields = ['subtotal', 'es_sobreprecio', 'diferencia_precio']

    def get_queryset(self, request):
        """Optimizar consultas"""
        return super().get_queryset(request).select_related(
            'egreso', 'producto_tipico', 'egreso__proveedor'
        )
