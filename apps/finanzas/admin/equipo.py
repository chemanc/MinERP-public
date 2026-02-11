"""
Admin para Equipos
"""
from unfold.admin import ModelAdmin
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from apps.finanzas.models import Equipo
from apps.core.admin_mixins import CompactFormMixin
from apps.core.mixins import EmpresaFilterMixin


class EquipoAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para Equipos con gestión de participaciones"""
    list_display = [
        'nombre', 'fecha_adquisicion', 'valor_total', 'acciones_totales_display',
        'acciones_asignadas_display', 'porcentaje_asignado_display', 'activo'
    ]
    list_filter = ['activo', 'fecha_adquisicion']
    search_fields = ['nombre', 'descripcion']
    readonly_fields = [
        'acciones_asignadas_display', 'acciones_disponibles_display',
        'porcentaje_asignado_display', 'resumen_participaciones', 'created_by', 'created_at', 'updated_at'
    ]

    fieldsets = (
        ('Información del Equipo', {
            'fields': ('nombre', 'descripcion', 'fecha_adquisicion', 'valor_total', 'activo')
        }),
        ('Gestión de Acciones', {
            'fields': ('acciones_no_registrales_totales', 'acciones_asignadas_display', 'acciones_disponibles_display', 'porcentaje_asignado_display')
        }),
        ('Participaciones Detalladas', {
            'fields': ('resumen_participaciones',),
            'classes': ('collapse',)
        }),
        ('Auditoría', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def acciones_totales_display(self, obj):
        """Acciones totales formateadas"""
        return f"{obj.acciones_no_registrales_totales} acciones"
    acciones_totales_display.short_description = "Acciones Totales"

    def acciones_asignadas_display(self, obj):
        """Acciones asignadas con barra visual"""
        if not obj or not obj.pk or not obj.acciones_no_registrales_totales:
            return format_html('<span style="color: gray;">-</span>')
        asignadas = float(obj.acciones_asignadas or 0)
        total = float(obj.acciones_no_registrales_totales or 0)
        porcentaje = (asignadas / total * 100) if total > 0 else 0

        color = 'green' if porcentaje == 100 else 'orange' if porcentaje >= 50 else 'red'
        return format_html(
            '<div style="display: flex; align-items: center;">'
            '<div style="background: #f0f0f0; width: 100px; height: 20px; border-radius: 10px; position: relative; margin-right: 10px;">'
            '<div style="background: {}; width: {}%; height: 100%; border-radius: 10px;"></div>'
            '</div>'
            '<span>{}</span>'
            '</div>',
            color, porcentaje, "{:.1f} / {:.1f}".format(asignadas, total)
        )
    acciones_asignadas_display.short_description = "Asignadas"

    def acciones_disponibles_display(self, obj):
        """Acciones disponibles"""
        if not obj or not obj.pk:
            return format_html('<span style="color: gray;">-</span>')
        disponibles = float(obj.acciones_disponibles or 0)
        color = 'red' if disponibles == 0 else 'green'
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color, "{:.1f}".format(disponibles)
        )
    acciones_disponibles_display.short_description = "Disponibles"

    def porcentaje_asignado_display(self, obj):
        """Porcentaje asignado con colores"""
        if not obj or not obj.pk:
            return format_html('<span style="color: gray;">-</span>')
        porcentaje = float(obj.porcentaje_asignado or 0)
        if porcentaje == 100:
            color = 'green'
            icono = '✓'
        elif porcentaje >= 50:
            color = 'orange'
            icono = '⚠'
        else:
            color = 'red'
            icono = '✗'

        return format_html(
            '<span style="color: {}; font-weight: bold;">{} {}</span>',
            color, icono, "{:.1f}%".format(porcentaje)
        )
    porcentaje_asignado_display.short_description = "% Asignado"

    def resumen_participaciones(self, obj):
        """Resumen detallado de participaciones"""
        if not obj.pk:
            return "Guardar primero para ver resumen"

        participaciones = obj.participaciones_no_registrales.filter(activa=True).order_by('-cantidad_acciones')

        if not participaciones.exists():
            return mark_safe('<div style="color: orange;">No hay participaciones asignadas</div>')

        html = '<div style="background: #f8f9fa; padding: 15px; border-radius: 5px;">'
        html += '<h4 style="margin-top: 0;">📋 Participaciones por Socio</h4>'
        html += '<table style="width: 100%; border-collapse: collapse;">'
        html += '<tr style="background: #e9ecef;"><th style="padding: 8px; text-align: left;">Socio</th><th style="padding: 8px;">Acciones</th><th style="padding: 8px;">%</th><th style="padding: 8px;">Fecha</th></tr>'

        for part in participaciones:
            porcentaje = (part.cantidad_acciones / obj.acciones_no_registrales_totales * 100) if obj.acciones_no_registrales_totales > 0 else 0
            html += f'''
            <tr>
                <td style="padding: 8px;">{part.socio.nombre_completo}</td>
                <td style="padding: 8px; text-align: center;">{part.cantidad_acciones}</td>
                <td style="padding: 8px; text-align: center;">{porcentaje:.1f}%</td>
                <td style="padding: 8px; text-align: center;">{part.fecha_asignacion}</td>
            </tr>
            '''

        html += '</table></div>'
        return mark_safe(html)
    resumen_participaciones.short_description = "Detalle de Participaciones"

    def save_model(self, request, obj, form, change):
        """Asignar created_by automáticamente"""
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
