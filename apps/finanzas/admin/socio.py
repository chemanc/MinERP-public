"""
Admin para Socio y sus participaciones/multas
"""
from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display
from unfold.contrib.filters.admin import (
    FieldTextFilter,
    RangeDateFilter,
    ChoicesDropdownFilter
)
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.db import models

from apps.finanzas.models import (
    Socio,
    ParticipacionRegistral,
    ParticipacionNoRegistral,
    MultaSocio
)
from apps.core.admin_mixins import CompactFormMixin
from apps.core.mixins import EmpresaFilterMixin
from apps.core.widgets import DatePickerWidget


# ========== INLINES ==========

class ParticipacionRegistralInline(TabularInline):
    """Inline para participaciones registrales en Socio"""
    model = ParticipacionRegistral
    extra = 0
    fields = ['cantidad_acciones', 'fecha_inscripcion', 'numero_partida_registral', 'activa']
    readonly_fields = ['created_by', 'created_at', 'updated_at']
    tab = True


class ParticipacionNoRegistralInline(TabularInline):
    """Inline para participaciones no registrales en Socio"""
    model = ParticipacionNoRegistral
    extra = 0
    fields = ['equipo', 'cantidad_acciones', 'fecha_asignacion', 'motivo_asignacion', 'activa']
    readonly_fields = ['created_by', 'created_at', 'updated_at']
    tab = True


class MultaSocioInline(TabularInline):
    """Inline para multas en Socio"""
    model = MultaSocio
    extra = 0
    fields = ['cuota', 'fecha_aplicacion', 'monto_multa', 'pagada', 'fecha_pago_multa', 'estado_display']
    readonly_fields = ['estado_display', 'created_by', 'created_at', 'updated_at']
    tab = True

    def estado_display(self, obj):
        """Estado de la multa con colores"""
        if obj and obj.pk:
            if obj.pagada:
                return format_html('<span style="color: green; font-weight: bold;">PAGADA</span>')
            else:
                return format_html('<span style="color: red; font-weight: bold;">PENDIENTE</span>')
        return "-"
    estado_display.short_description = "Estado"



# ========== ADMIN PRINCIPAL ==========

class SocioAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin completo para Socio con dashboard de participaciones"""
    list_display = [
        'nombre_completo', 'dni', 'estado_socio_display', 'fecha_ingreso',
        'participacion_total_display', 'al_dia_display', 'cuota_ingreso_display'
    ]
    list_filter = [
        ('nombres', FieldTextFilter),
        ('apellidos', FieldTextFilter),
        ('dni', FieldTextFilter),
        ('estado_socio', ChoicesDropdownFilter),
        ('fecha_ingreso', RangeDateFilter),
        'activo',
    ]
    list_filter_submit = True
    search_fields = ['nombres', 'apellidos', 'dni']
    readonly_fields = [
        'estado_socio_display', 'participacion_total_display', 'al_dia_display',
        'cuota_ingreso_display', 'resumen_financiero', 'created_by', 'created_at', 'updated_at'
    ]

    fieldsets = (
        ('Información Personal', {
            'fields': (('nombres', 'apellidos'), ('dni', 'telefono', 'email'), 'fecha_ingreso'),
            'classes': ['tab'],
        }),
        ('Estado y Participación', {
            'fields': ('estado_socio_display', 'participacion_total_display', 'al_dia_display', 'cuota_ingreso_display', 'activo'),
            'classes': ['tab'],
        }),
        ('Resumen Financiero', {
            'fields': ('resumen_financiero',),
            'classes': ['tab'],
        }),
        ('Auditoría', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    inlines = [ParticipacionRegistralInline, ParticipacionNoRegistralInline, MultaSocioInline]

    @display(description="Estado", label=True)
    def estado_socio_display(self, obj):
        """Estado del socio con badges de Unfold"""
        estado_map = {
            'PENDIENTE_CUOTA_INGRESO': (obj.get_estado_socio_display(), 'warning'),
            'ACTIVO': (obj.get_estado_socio_display(), 'success'),
            'MOROSO': (obj.get_estado_socio_display(), 'danger'),
            'SUSPENDIDO': (obj.get_estado_socio_display(), 'danger'),
            'INACTIVO': (obj.get_estado_socio_display(), 'gray')
        }
        return estado_map.get(obj.estado_socio, (obj.get_estado_socio_display(), 'default'))

    def participacion_total_display(self, obj):
        """Participación total con barra visual"""
        porcentaje = float(obj.porcentaje_participacion_total)
        if porcentaje > 0:
            color = 'green' if porcentaje >= 5 else 'orange' if porcentaje >= 1 else 'red'
            return format_html(
                '<div style="background: #f0f0f0; width: 100px; height: 20px; border-radius: 10px; position: relative;">'
                '<div style="background: {}; width: {}%; height: 100%; border-radius: 10px;"></div>'
                '<span style="position: absolute; width: 100%; text-align: center; line-height: 20px; font-size: 12px; font-weight: bold;">{}</span>'
                '</div>',
                color, min(porcentaje, 100), "{:.2f}%".format(porcentaje)
            )
        return format_html('<span style="color: red;">0%</span>')
    participacion_total_display.short_description = "Participación"

    @display(description="Cuotas", label=True)
    def al_dia_display(self, obj):
        """Estado de cuotas con badges de Unfold"""
        if obj.al_dia_con_cuotas:
            return '✓ AL DÍA', 'success'
        else:
            return '✗ CON DEUDAS', 'danger'

    @display(description="Cuota Ingreso", label=True)
    def cuota_ingreso_display(self, obj):
        """Estado de cuota de ingreso con badges de Unfold"""
        if obj.cuota_ingreso_completada:
            return '✓ COMPLETADA', 'success'
        else:
            return '⏳ PENDIENTE', 'warning'

    def resumen_financiero(self, obj):
        """Resumen financiero completo del socio"""
        if not obj.pk:
            return "Guardar primero para ver resumen"

        # Participaciones registrales
        part_registral = obj.participaciones_registrales.filter(activa=True).aggregate(
            total=models.Sum('cantidad_acciones')
        )['total'] or 0

        # Participaciones no registrales
        part_no_registral = obj.participaciones_no_registrales.filter(activa=True).aggregate(
            total=models.Sum('cantidad_acciones')
        )['total'] or 0

        # Cuotas pendientes
        cuotas_pendientes = []
        for cuota in obj.cuotas_asignadas.filter(activa=True):
            pagos = cuota.pagos_socios.filter(socio=obj).aggregate(
                total=models.Sum('monto_pagado')
            )['total'] or 0

            if pagos < cuota.valor_cuota:
                pendiente = cuota.valor_cuota - pagos
                cuotas_pendientes.append("• {}: S/{:.2f}".format(cuota.get_tipo_cuota_display(), float(pendiente)))

        # Multas pendientes
        multas_pendientes = obj.multas.filter(pagada=False).count()
        monto_multas = obj.multas.filter(pagada=False).aggregate(
            total=models.Sum('monto_multa')
        )['total'] or 0

        porcentaje_total = float(obj.porcentaje_participacion_total)
        cuotas_texto = "• ✅ Todas las cuotas al día" if not cuotas_pendientes else "<br>".join(cuotas_pendientes)
        color_fondo = '#d4edda' if obj.al_dia_con_cuotas else '#f8d7da'
        estado_texto = '✅ SOCIO AL DÍA' if obj.al_dia_con_cuotas else '❌ SOCIO CON DEUDAS'

        html = """
        <div style="background: #f8f9fa; padding: 15px; border-radius: 5px; font-family: monospace;">
            <h4 style="margin-top: 0; color: #333;">📊 Resumen Financiero</h4>

            <div style="margin-bottom: 10px;">
                <strong>💼 Participaciones:</strong><br>
                • Registrales: {} acciones<br>
                • No Registrales: {} acciones<br>
                • <strong>Total: {:.2f}%</strong>
            </div>

            <div style="margin-bottom: 10px;">
                <strong>💰 Estado de Cuotas:</strong><br>
                {}
            </div>

            <div style="margin-bottom: 10px;">
                <strong>⚠️ Multas:</strong><br>
                • Pendientes: {}<br>
                • Monto total: S/{:.2f}
            </div>

            <div style="background: {}; padding: 10px; border-radius: 3px; margin-top: 10px;">
                <strong>Estado General: {}</strong>
            </div>
        </div>
        """.format(
            part_registral, part_no_registral, porcentaje_total,
            cuotas_texto,
            multas_pendientes, float(monto_multas),
            color_fondo, estado_texto
        )
        return mark_safe(html)
    resumen_financiero.short_description = "Resumen Financiero Completo"

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        """Personalizar widgets específicos"""
        formfield = super().formfield_for_dbfield(db_field, request, **kwargs)

        # Campos de fecha con selector de año mejorado
        if db_field.name == 'fecha_ingreso':
            formfield.widget = DatePickerWidget()

        return formfield

    def save_model(self, request, obj, form, change):
        """Asignar created_by automáticamente"""
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def save_formset(self, request, form, formset, change):
        """Asignar created_by y empresa_id automáticamente en inlines"""
        instances = formset.save(commit=False)
        empresa_actual = getattr(request, 'empresa_actual', None)

        for instance in instances:
            if not instance.pk:
                instance.created_by = request.user

                # Asignar empresa_id si el modelo lo requiere
                if hasattr(instance.__class__, 'empresa') and empresa_actual:
                    instance.empresa = empresa_actual

            instance.save()
        formset.save_m2m()
