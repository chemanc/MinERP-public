"""
Admin para Cuotas y Pagos de Socios
"""
from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.filters.admin import (
    RangeDateFilter,
    RangeNumericFilter,
    ChoicesDropdownFilter
)
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.db import models
from apps.finanzas.models import Cuota, PagoSocio
from apps.core.admin_mixins import CompactFormMixin
from apps.core.mixins import EmpresaFilterMixin


class PagoSocioInline(TabularInline):
    """Inline para pagos en Cuota"""
    model = PagoSocio
    extra = 0
    fields = ['socio', 'fecha_pago', 'monto_pagado', 'cuenta_destino', 'es_sobrepago_display']
    readonly_fields = ['es_sobrepago_display', 'created_by', 'created_at', 'updated_at']
    tab = True

    def es_sobrepago_display(self, obj):
        """Mostrar si es sobrepago con colores"""
        if obj and obj.pk:
            if obj.es_sobrepago:
                return format_html(
                    '<span style="color: orange; font-weight: bold;">SÍ (Excedente: S/{:.2f})</span>',
                    obj.excedente_pago
                )
            return format_html('<span style="color: green;">No</span>')
        return "-"
    es_sobrepago_display.short_description = "¿Sobrepago?"



class CuotaAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para Cuotas con gestión de pagos"""
    list_display = [
        'get_tipo_cuota_display', 'valor_cuota', 'fecha_vencimiento',
        'estado_display', 'participantes_count', 'completada_display'
    ]
    list_filter = [
        ('tipo_cuota', ChoicesDropdownFilter),
        ('fecha_establecimiento', RangeDateFilter),
        ('fecha_vencimiento', RangeDateFilter),
        ('valor_cuota', RangeNumericFilter),
        'activa',
    ]
    list_filter_submit = True
    search_fields = ['descripcion']
    filter_horizontal = ['participantes']
    readonly_fields = [
        'estado_display', 'completada_display', 'plazo_restante_display',
        'resumen_pagos', 'created_by', 'created_at', 'updated_at'
    ]

    fieldsets = (
        ('Información de la Cuota', {
            'fields': ('tipo_cuota', 'fecha_establecimiento', 'fecha_vencimiento', 'valor_cuota', 'descripcion', 'activa')
        }),
        ('Participantes', {
            'fields': ('participantes',)
        }),
        ('Estado Actual', {
            'fields': ('estado_display', 'completada_display', 'plazo_restante_display')
        }),
        ('Resumen de Pagos', {
            'fields': ('resumen_pagos',),
            'classes': ('collapse',)
        }),
        ('Auditoría', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    inlines = [PagoSocioInline]

    def participantes_count(self, obj):
        """Cantidad de participantes"""
        count = obj.participantes.count()
        return format_html('{} socios', count)
    participantes_count.short_description = "Participantes"

    def estado_display(self, obj):
        """Estado calculado con colores"""
        estado = obj.estado_calculado
        colores = {
            'VIGENTE': 'green',
            'VENCIDA': 'red',
            'COMPLETADA': 'blue'
        }
        iconos = {
            'VIGENTE': '⏳',
            'VENCIDA': '⚠️',
            'COMPLETADA': '✅'
        }
        return format_html(
            '<span style="color: {}; font-weight: bold;">{} {}</span>',
            colores.get(estado, 'black'), iconos.get(estado, ''), estado
        )
    estado_display.short_description = "Estado"

    def completada_display(self, obj):
        """Indicador de completada"""
        if obj.esta_completamente_pagada:
            return format_html('<span style="color: green; font-size: 16px;">✅</span>')
        else:
            return format_html('<span style="color: red; font-size: 16px;">❌</span>')
    completada_display.short_description = "Completada"

    def plazo_restante_display(self, obj):
        """Días restantes con colores"""
        dias = obj.plazo_dias_restantes
        if dias > 7:
            color = 'green'
        elif dias > 0:
            color = 'orange'
        else:
            color = 'red'

        return format_html(
            '<span style="color: {}; font-weight: bold;">{} días</span>',
            color, dias
        )
    plazo_restante_display.short_description = "Días Restantes"

    def resumen_pagos(self, obj):
        """Resumen detallado de pagos por socio"""
        if not obj.pk:
            return "Guardar primero para ver resumen"

        html = '<div style="background: #f8f9fa; padding: 15px; border-radius: 5px;">'
        html += '<h4 style="margin-top: 0;">💰 Estado de Pagos por Socio</h4>'
        html += '<table style="width: 100%; border-collapse: collapse; background: white;">'
        html += '<tr style="background: #e9ecef;"><th style="padding: 8px;">Socio</th><th style="padding: 8px;">Pagado</th><th style="padding: 8px;">Pendiente</th><th style="padding: 8px;">Estado</th></tr>'

        for socio in obj.participantes.all():
            pagado_raw = obj.pagos_socios.filter(socio=socio).aggregate(
                total=models.Sum('monto_pagado')
            )['total'] or 0

            # Convertir explícitamente a float para evitar SafeString
            pagado = float(pagado_raw)
            pendiente = float(obj.valor_cuota) - pagado
            estado = "✅ COMPLETO" if pendiente <= 0 else "❌ PENDIENTE"
            color_estado = "green" if pendiente <= 0 else "red"

            html += f'''
            <tr>
                <td style="padding: 8px;">{socio.nombre_completo}</td>
                <td style="padding: 8px; text-align: right;">S/ {pagado:.2f}</td>
                <td style="padding: 8px; text-align: right;">S/ {max(pendiente, 0):.2f}</td>
                <td style="padding: 8px; color: {color_estado}; font-weight: bold;">{estado}</td>
            </tr>
            '''

        html += '</table></div>'
        return mark_safe(html)
    resumen_pagos.short_description = "Detalle de Pagos"

    def save_model(self, request, obj, form, change):
        """Asignar created_by automáticamente"""
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def save_formset(self, request, form, formset, change):
        """
        Manejo inteligente de inlines dependientes.
        Asigna created_by, empresa_id y maneja dependencias entre participantes y pagos.
        """
        # Primero identificar si este formset es de PagoSocio
        is_pago_formset = hasattr(formset, 'model') and formset.model.__name__ == 'PagoSocio'
        empresa_actual = getattr(request, 'empresa_actual', None)

        if is_pago_formset:
            # Para PagoSocio, necesitamos validar que los socios estén en participantes
            cuota = form.instance

            # Obtener participantes del formulario principal (incluyendo los recién añadidos)
            participantes_form = form.cleaned_data.get('participantes', [])
            participantes_actuales = set(cuota.participantes.all())
            participantes_nuevos = set(participantes_form) - participantes_actuales

            # Si hay participantes nuevos, los agregamos temporalmente para la validación
            if participantes_nuevos:
                cuota.participantes.add(*participantes_nuevos)

        # Guardar instancias con created_by y empresa_id
        instances = formset.save(commit=False)
        for instance in instances:
            if not instance.pk:
                if hasattr(instance, 'created_by'):
                    instance.created_by = request.user

                # Asignar empresa_id si el modelo lo requiere
                if hasattr(instance.__class__, 'empresa') and empresa_actual:
                    instance.empresa = empresa_actual

            # Validación adicional para PagoSocio
            if is_pago_formset and hasattr(instance, 'socio'):
                if instance.socio and instance.socio not in form.instance.participantes.all():
                    # Si el socio no está en participantes, agregarlo automáticamente
                    form.instance.participantes.add(instance.socio)

            instance.save()

        formset.save_m2m()
