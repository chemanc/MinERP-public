"""
Configuración del Django Admin para el módulo Personal
Incluye dashboard en tiempo real, gestión completa de trabajadores,
y funcionalidades específicas del negocio minero.
"""

from django.contrib import admin
from django.contrib import messages
from unfold.admin import ModelAdmin, TabularInline, StackedInline
from unfold.decorators import display, action
from unfold.contrib.filters.admin import (
    FieldTextFilter,
    RangeDateFilter,
    RangeNumericFilter,
    SingleNumericFilter,
    RelatedDropdownFilter,
    ChoicesDropdownFilter
)
from unfold.widgets import (
    UnfoldAdminSelectWidget,
    UnfoldAdminTextInputWidget
)
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.urls import reverse
from django.db import models
from django import forms
from django.forms import TextInput, Textarea
from django.shortcuts import render, redirect
from django.http import HttpResponseRedirect
from datetime import date

from .models import (
    RegimenLaboral, Cargo, HistorialSueldo, Trabajador,
    CuentaBancaria, EventoLaboral, Pago, RegistroTrabajo, PeriodoPagado
)
from apps.core.admin_mixins import CompactFormMixin
from apps.core.mixins import EmpresaFilterMixin
from apps.core.widgets import DatePickerWidget


# Configuración global del admin
admin.site.site_header = "MinERP - Sistema de Gestión Minera"
admin.site.site_title = "MinERP Admin"
admin.site.index_title = "Panel de Administración"


# ========== FORMULARIOS PARA ACCIONES ==========

class CambiarRegimenForm(forms.Form):
    """Formulario para cambiar régimen laboral de múltiples trabajadores"""
    regimen = forms.ModelChoiceField(
        queryset=RegimenLaboral.objects.filter(activo=True),
        label="Nuevo Régimen Laboral",
        widget=UnfoldAdminSelectWidget
    )
    motivo = forms.CharField(
        label="Motivo del Cambio",
        required=False,
        widget=UnfoldAdminTextInputWidget(attrs={'placeholder': 'Ej: Cambio de política laboral'})
    )


# ========== INLINES ==========

class HistorialSueldoInline(TabularInline):
    """Inline para gestionar historial de sueldos en la página de cargo"""
    model = HistorialSueldo
    extra = 0
    readonly_fields = ('created_at', 'created_by')
    fields = ('fecha_vigencia', 'sueldo_anterior', 'sueldo_actual', 'motivo', 'observaciones')

    def get_readonly_fields(self, request, obj=None):
        # La fecha vigencia siempre puede editarse
        return self.readonly_fields


class RegimenLaboralAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    list_display = ('empresa', 'nombre', 'dias_trabajo', 'dias_descanso', 'get_tipo_regimen', 'dias_totales', 'activo', 'created_at')
    list_filter = ('empresa', 'activo', 'created_at')
    search_fields = ('nombre', 'descripcion')
    readonly_fields = ('created_at', 'updated_at', 'created_by')

    fieldsets = (
        ('Información Básica', {
            'fields': ('nombre', 'descripcion', 'activo')
        }),
        ('Configuración del Régimen', {
            'fields': ('dias_trabajo', 'dias_descanso'),
            'description': 'Define los días de trabajo y descanso. Usar 0 en descanso para régimen perpetuo (ej: 20x0)',
            'classes': ('compressed',)
        }),
        ('Auditoría', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )

    @display(description="Tipo", label=True)
    def get_tipo_regimen(self, obj):
        """Mostrar badge según tipo de régimen"""
        if obj.dias_descanso == 0:
            return "PERPETUO", "warning"
        return "CICLO NORMAL", "success"

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class CargoAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    list_display = ('empresa', 'nombre', 'get_nivel_display', 'get_sueldo_actual', 'activo', 'created_at')
    list_filter = ('empresa', 'nivel_jerarquico', 'activo', 'created_at')
    search_fields = ('nombre', 'descripcion')
    readonly_fields = ('created_at', 'updated_at', 'created_by')
    inlines = [HistorialSueldoInline]

    fieldsets = (
        ('Información del Cargo', {
            'fields': (('nombre', 'nivel_jerarquico', 'activo'), 'descripcion'),
            'classes': ('compressed',)
        }),
        ('Auditoría', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )

    @display(description="Nivel Jerárquico", label=True)
    def get_nivel_display(self, obj):
        """Muestra el nivel jerárquico con su nombre"""
        nivel_map = {
            1: ('OPERARIO', 'info'),
            2: ('SUPERVISOR', 'success'),
            3: ('JEFE', 'warning'),
            4: ('GERENTE', 'danger')
        }
        display_text, color = nivel_map.get(obj.nivel_jerarquico, (obj.get_nivel_jerarquico_display(), 'default'))
        return f"{obj.nivel_jerarquico} - {display_text}", color

    @display(description="Sueldo Actual")
    def get_sueldo_actual(self, obj):
        """Muestra el sueldo actual vigente"""
        try:
            sueldo = HistorialSueldo.obtener_sueldo_vigente(obj, date.today())
            return f"S/ {sueldo:,.2f}"
        except ValueError:
            return "Sin historial"

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def save_formset(self, request, form, formset, change):
        """Manejar el inline de HistorialSueldo"""
        if formset.model == HistorialSueldo:
            instances = formset.save(commit=False)
            empresa_actual = getattr(request, 'empresa_actual', None)

            for instance in instances:
                if not instance.pk:  # Nuevo objeto
                    instance.created_by = request.user

                    # Asignar empresa_id si el modelo lo requiere
                    if hasattr(instance.__class__, 'empresa') and empresa_actual:
                        instance.empresa = empresa_actual

                    # Obtener sueldo anterior automáticamente
                    if instance.cargo:
                        sueldo_anterior = HistorialSueldo.objects.filter(
                            cargo=instance.cargo,
                            fecha_vigencia__lt=instance.fecha_vigencia
                        ).order_by('-fecha_vigencia').first()

                        if sueldo_anterior:
                            instance.sueldo_anterior = sueldo_anterior.sueldo_actual
                instance.save()
            formset.save_m2m()
        else:
            super().save_formset(request, form, formset, change)


class CuentaBancariaInline(TabularInline):
    """Inline para gestionar cuentas bancarias del trabajador"""
    model = CuentaBancaria
    extra = 0
    max_num = 3  # Máximo 3 cuentas por trabajador
    readonly_fields = ('created_at', 'created_by')
    fields = ('banco', 'numero_cuenta', 'cci', 'tipo_cuenta', 'es_principal', 'activa')
    tab = True


class EventoLaboralInline(TabularInline):
    """Inline para gestionar eventos laborales del trabajador"""
    model = EventoLaboral
    extra = 0
    readonly_fields = ('created_at', 'created_by', 'periodo_relacionado')
    fields = ('tipo', 'fecha', 'descripcion', 'monto_ajuste', 'cantidad_jornadas', 'periodo_relacionado')
    tab = True


class RegistroTrabajoInline(TabularInline):
    """Inline para mostrar registros de trabajo desde la vista de trabajador"""
    model = RegistroTrabajo
    extra = 0
    fields = (
        'periodo_pagado', 'regimen', 'fecha_subida', 'fecha_bajada',
        'fecha_inicio_descanso', 'fecha_fin_descanso', 'fecha_retorno',
        'dias_trabajados_efectivos', 'dias_jornadas_extra', 'cantidad_regadas_adicionales',
        'ciclo_completado', 'created_at'
    )
    readonly_fields = fields  # Todos los campos son readonly
    can_delete = False
    tab = True

    def has_add_permission(self, request, obj=None):
        """No permitir agregar registros manualmente"""
        return False

    def get_queryset(self, request):
        """Mostrar registros ordenados por fecha más reciente"""
        return super().get_queryset(request).order_by('-fecha_subida')


class TrabajadorAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    list_display = (
        'empresa', 'nombre_completo', 'dni', 'cargo_actual', 'estado_laboral',
        'get_estado_tiempo_real', 'get_sueldo_vigente', 'fecha_ultima_subida'
    )
    list_filter = [
        'empresa',
        ('nombres', FieldTextFilter),
        ('apellidos', FieldTextFilter),
        ('dni', FieldTextFilter),
        ('estado_laboral', ChoicesDropdownFilter),
        ('cargo_actual', RelatedDropdownFilter),
        ('regimen_actual', RelatedDropdownFilter),
        ('fecha_contratacion', RangeDateFilter),
        ('fecha_retiro', RangeDateFilter),
    ]
    list_filter_submit = True
    search_fields = ('nombres', 'apellidos', 'dni')
    readonly_fields = ('created_at', 'updated_at', 'created_by', 'get_dashboard_info', 'fecha_ultima_subida')
    inlines = [CuentaBancariaInline, EventoLaboralInline, RegistroTrabajoInline]
    actions = ['cambiar_regimen_masivo']

    # Override para campo motivo_retiro (más grande)
    formfield_overrides = {
        models.TextField: {
            'widget': Textarea(attrs={'rows': 2, 'style': 'resize: vertical;'})
        },
    }

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        """Personalizar widgets específicos"""
        formfield = super().formfield_for_dbfield(db_field, request, **kwargs)

        # Campo motivo_retiro necesita más espacio
        if db_field.name == 'motivo_retiro':
            formfield.widget = Textarea(attrs={'rows': 4, 'style': 'resize: vertical;'})

        # Campos de fecha con selector de año mejorado
        if db_field.name in ['fecha_nacimiento', 'fecha_contratacion', 'fecha_inicio_labores', 'fecha_retiro']:
            formfield.widget = DatePickerWidget()

        return formfield

    fieldsets = (
        # Dashboard fuera de tabs (sin 'tab' class)
        ('Dashboard en Tiempo Real', {
            'fields': ('get_dashboard_info',),
            'description': 'Estado actual del trabajador calculado dinámicamente',
        }),
        # Tabs de información
        ('Datos Personales', {
            'fields': (('nombres', 'apellidos'), ('dni', 'fecha_nacimiento', 'telefono'), 'direccion'),
            'classes': ['tab'],
        }),
        ('Datos Laborales', {
            'fields': (
                ('fecha_contratacion', 'fecha_inicio_labores'),
                ('estado_laboral', 'fecha_retiro'),
                'motivo_retiro'
            ),
            'classes': ['tab'],
        }),
        ('Condición Actual', {
            'fields': (('cargo_actual', 'regimen_actual'), 'fecha_ultima_subida'),
            'description': 'Configuración laboral vigente. La fecha de última subida se actualiza automáticamente por eventos (regreso pronto, etc.)',
            'classes': ['tab'],
        }),
        # Auditoría como desplegable
        ('Auditoría', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )

    @display(description="Estado Actual", label=True)
    def get_estado_tiempo_real(self, obj):
        """Muestra el estado calculado en tiempo real con badges de Unfold"""
        if obj.estado_laboral != 'ACTIVO':
            return obj.get_estado_laboral_display(), 'gray'

        estado_info = obj.get_estado_actual_calculado()
        if estado_info['estado'] == 'TRABAJANDO':
            return f"🟢 {estado_info['descripcion']}", 'success'
        elif estado_info['estado'] == 'DESCANSANDO':
            return f"🔵 {estado_info['descripcion']}", 'info'
        elif estado_info['estado'] == 'JORNADAS_EXTRA':
            return f"⚡ {estado_info['descripcion']}", 'warning'
        elif estado_info['estado'] == 'CICLO_COMPLETADO':
            return f"🟡 {estado_info['descripcion']}", 'warning'
        else:
            return estado_info['descripcion'], 'default'

    def get_sueldo_vigente(self, obj):
        """Muestra el sueldo vigente actual"""
        try:
            sueldo = obj.get_sueldo_vigente_actual()
            return f"S/ {sueldo:,.2f}"
        except ValueError:
            return "Sin historial"
    get_sueldo_vigente.short_description = "Sueldo Vigente"

    def get_dashboard_info(self, obj):
        """Genera el dashboard completo del trabajador"""
        if not obj.pk:
            return format_html(
                '<div style="background: #e3f2fd; color: #0d47a1; padding: 15px; border-radius: 5px; border: 1px solid #0d47a1;">'
                '<h4 style="color: #0d47a1; margin: 0 0 10px 0;">🔵 Nuevo Trabajador</h4>'
                '<p style="color: #0d47a1; margin: 0;">Guarde el trabajador para ver el dashboard en tiempo real.</p>'
                '</div>'
            )

        if obj.estado_laboral != 'ACTIVO' or not obj.fecha_ultima_subida:
            return format_html(
                '<div style="background: #fff3e0; color: #e65100; padding: 15px; border-radius: 5px; border: 1px solid #e65100;">'
                '<h4 style="color: #e65100; margin: 0 0 10px 0;">⚠️ Estado: {}</h4>'
                '<p style="color: #e65100; margin: 0;">No hay información de tracking disponible.</p>'
                '</div>',
                obj.get_estado_laboral_display()
            )

        estado_info = obj.get_estado_actual_calculado()
        fechas_info = obj.get_fechas_proyectadas()

        # Color según el estado (con texto oscuro para mejor visibilidad)
        if estado_info['estado'] == 'TRABAJANDO':
            color = '#d4edda'
            text_color = '#155724'
            icon = '🟢'
        elif estado_info['estado'] == 'DESCANSANDO':
            color = '#cce5ff'
            text_color = '#004085'
            icon = '🔵'
        elif estado_info['estado'] == 'JORNADAS_EXTRA':
            color = '#fff3cd'
            text_color = '#856404'
            icon = '⚡'
        elif estado_info['estado'] == 'CICLO_COMPLETADO':
            color = '#fff3cd'
            text_color = '#856404'
            icon = '✅'
        elif estado_info['estado'] == 'PENDIENTE_PAGO':
            color = '#fff3cd'
            text_color = '#856404'
            icon = '⏳'
        elif estado_info['estado'] == 'SIN_REGISTRO':
            color = '#f8d7da'
            text_color = '#721c24'
            icon = '⚠️'
        else:
            color = '#f8d7da'
            text_color = '#721c24'
            icon = '🔴'

        # Si no hay fechas (trabajador sin registros), mostrar mensaje simplificado
        if not fechas_info:
            html = f'''
            <div style="background: {color}; color: {text_color}; padding: 15px; border-radius: 5px; margin: 10px 0; border: 1px solid {text_color};">
                <h4 style="color: {text_color}; margin: 0 0 15px 0;">{icon} {estado_info["descripcion"]}</h4>

                <div style="margin-top: 15px;">
                    <strong style="color: {text_color};">💰 Información Básica:</strong><br>
                    <span style="color: {text_color};">
                    • Régimen: {obj.regimen_actual.nombre}<br>
                    • Cargo: {obj.cargo_actual.nombre}<br>
                    • Sueldo vigente: S/ {obj.get_sueldo_vigente_actual():,.2f}
                    </span>
                </div>
            </div>
            '''
        else:
            html = f'''
            <div style="background: {color}; color: {text_color}; padding: 15px; border-radius: 5px; margin: 10px 0; border: 1px solid {text_color};">
                <h4 style="color: {text_color}; margin: 0 0 15px 0;">{icon} {estado_info["descripcion"]}</h4>

                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-top: 15px;">
                    <div>
                        <strong style="color: {text_color};">📅 Fechas del Ciclo:</strong><br>
                        <span style="color: {text_color};">
                        • Fecha subida: {fechas_info["fecha_subida"]}<br>
                        • Bajada proyectada: {fechas_info["fecha_bajada_proyectada"]}<br>
                        • Inicio descanso: {fechas_info["fecha_inicio_descanso"]}<br>
                        • Fin descanso: {fechas_info["fecha_fin_descanso"]}<br>
                        • Retorno proyectado: {fechas_info["fecha_retorno_proyectada"]}
                        </span>
                    </div>
                    <div>
                        <strong style="color: {text_color};">💰 Información de Pago:</strong><br>
                        <span style="color: {text_color};">
                        • Régimen: {obj.regimen_actual.nombre}<br>
                        • Cargo: {obj.cargo_actual.nombre}<br>
                        • Sueldo vigente: S/ {obj.get_sueldo_vigente_actual():,.2f}<br>
                        • Próximo pago: {fechas_info["proximo_pago_proyectado"]}
                        </span>
                    </div>
                </div>
            </div>
            '''
        return mark_safe(html)
    get_dashboard_info.short_description = "Dashboard en Tiempo Real"

    @admin.action(description="Cambiar régimen laboral de trabajadores seleccionados")
    def cambiar_regimen_masivo(self, request, queryset):
        """Acción para cambiar el régimen laboral de múltiples trabajadores"""
        if 'apply' in request.POST:
            form = CambiarRegimenForm(request.POST)
            if form.is_valid():
                regimen = form.cleaned_data['regimen']
                motivo = form.cleaned_data['motivo']
                count = 0

                for trabajador in queryset.filter(estado_laboral='ACTIVO'):
                    trabajador.regimen_actual = regimen
                    trabajador.save()
                    count += 1

                self.message_user(
                    request,
                    f"Se actualizó el régimen laboral de {count} trabajador(es) a '{regimen.nombre}'.",
                    messages.SUCCESS
                )
                return HttpResponseRedirect(request.get_full_path())
        else:
            form = CambiarRegimenForm()

        return render(
            request,
            'admin/personal/cambiar_regimen_form.html',
            {
                'form': form,
                'trabajadores': queryset,
                'title': 'Cambiar Régimen Laboral',
            }
        )

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def save_formset(self, request, form, formset, change):
        """
        Manejar los inlines de CuentaBancaria y EventoLaboral.

        El mixin EmpresaFilterMixin ya asigna empresa_id automáticamente,
        aquí solo agregamos lógica adicional como created_by.
        """
        instances = formset.save(commit=False)
        empresa_actual = getattr(request, 'empresa_actual', None)

        for instance in instances:
            if not instance.pk:  # Nuevo objeto
                instance.created_by = request.user

                # Asignar empresa_id si el modelo lo requiere
                if hasattr(instance.__class__, 'empresa') and empresa_actual:
                    instance.empresa = empresa_actual

            instance.save()
        formset.save_m2m()



class EventoLaboralAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    list_display = ('empresa', 'trabajador', 'tipo', 'fecha', 'get_periodo_display', 'descripcion_corta', 'monto_ajuste', 'created_at')
    list_filter = [
        'empresa',
        ('tipo', ChoicesDropdownFilter),
        ('fecha', RangeDateFilter),
        ('created_at', RangeDateFilter),
        ('periodo_relacionado', RelatedDropdownFilter),
        ('monto_ajuste', RangeNumericFilter),
    ]
    list_filter_submit = True
    search_fields = ('trabajador__nombres', 'trabajador__apellidos', 'descripcion')
    readonly_fields = ('created_at', 'updated_at', 'created_by')

    fieldsets = (
        ('Información del Evento', {
            'fields': (('trabajador', 'tipo', 'fecha'), 'descripcion'),
            'classes': ('compressed',)
        }),
        ('Vinculación a Periodo', {
            'fields': ('periodo_relacionado',),
            'description': 'Opcional: Vincular este evento a un periodo pagado específico'
        }),
        ('Parámetros del Evento', {
            'fields': (
                ('monto_ajuste', 'cantidad_jornadas'),
                ('nuevo_cargo', 'nuevo_regimen'),
                ('nueva_fecha_subida', 'duracion_bono_dias', 'regenera_ciclo'),
                'justificacion'
            ),
            'description': 'Complete solo los campos relevantes según el tipo de evento',
            'classes': ('compressed',)
        }),
        ('Auditoría', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )

    def get_periodo_display(self, obj):
        """Mostrar periodo relacionado si existe"""
        if obj.periodo_relacionado:
            return f"{obj.periodo_relacionado.fecha_inicio_trabajo.strftime('%d/%m/%Y')} - {obj.periodo_relacionado.fecha_fin_trabajo.strftime('%d/%m/%Y')}"
        return "Sin periodo"
    get_periodo_display.short_description = "Periodo Relacionado"

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Filtrar periodos por trabajador cuando sea posible"""
        if db_field.name == "periodo_relacionado":
            # Si hay un trabajador en el request, filtrar sus periodos
            if hasattr(request, '_obj_') and request._obj_ and hasattr(request._obj_, 'trabajador'):
                kwargs["queryset"] = PeriodoPagado.objects.filter(trabajador=request._obj_.trabajador)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def descripcion_corta(self, obj):
        """Muestra una descripción corta del evento"""
        return obj.descripcion[:50] + "..." if len(obj.descripcion) > 50 else obj.descripcion
    descripcion_corta.short_description = "Descripción"

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class PagoAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Administración para pagos individuales (vouchers, depósitos)"""
    list_display = (
        'empresa',
        'periodo_pagado',
        'get_trabajador_display',
        'fecha_pago',
        'get_monto_display',
        'descripcion',
        'observaciones'
    )
    list_filter = [
        'empresa',
        ('fecha_pago', RangeDateFilter),
        ('periodo_pagado__trabajador__cargo_actual', RelatedDropdownFilter),
        ('monto', RangeNumericFilter),
    ]
    list_filter_submit = True
    search_fields = (
        'periodo_pagado__trabajador__nombres',
        'periodo_pagado__trabajador__apellidos',
        'descripcion',
        'observaciones'
    )
    readonly_fields = ('created_at', 'updated_at', 'created_by')

    fieldsets = (
        ('Información del Pago Individual', {
            'fields': (('periodo_pagado', 'fecha_pago', 'monto'), 'descripcion'),
            'classes': ('compressed',)
        }),
        ('Documentación', {
            'fields': ('voucher', 'observaciones')
        }),
        ('Auditoría', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )

    def get_trabajador_display(self, obj):
        """Mostrar trabajador del periodo"""
        return obj.periodo_pagado.trabajador.nombre_completo
    get_trabajador_display.short_description = "Trabajador"

    def get_monto_display(self, obj):
        """Mostrar monto del pago"""
        return f"S/ {obj.monto:,.2f}"
    get_monto_display.short_description = "Monto"

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class RegistroTrabajoAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    list_display = (
        'empresa', 'trabajador', 'regimen', 'fecha_subida', 'fecha_bajada',
        'dias_trabajados_efectivos', 'ciclo_completado', 'periodo_pagado'
    )
    list_filter = ('empresa', 'ciclo_completado', 'regimen', 'fecha_subida', 'created_at')
    search_fields = ('trabajador__nombres', 'trabajador__apellidos')
    readonly_fields = (
        'trabajador', 'regimen', 'periodo_pagado',
        'fecha_subida', 'fecha_bajada', 'fecha_inicio_descanso',
        'fecha_fin_descanso', 'fecha_retorno',
        'dias_trabajados_efectivos', 'dias_jornadas_extra', 'cantidad_regadas_adicionales',
        'ciclo_completado', 'duracion_ciclo_dias',
        'created_at', 'updated_at', 'created_by'
    )

    fieldsets = (
        ('Información del Registro', {
            'fields': (('trabajador', 'regimen', 'periodo_pagado'),),
            'classes': ('compressed',)
        }),
        ('Fechas del Ciclo', {
            'fields': (
                ('fecha_subida', 'fecha_bajada'),
                ('fecha_inicio_descanso', 'fecha_fin_descanso', 'fecha_retorno')
            ),
            'classes': ('compressed',)
        }),
        ('Métricas del Trabajo', {
            'fields': (
                ('dias_trabajados_efectivos', 'dias_jornadas_extra', 'cantidad_regadas_adicionales'),
                ('ciclo_completado', 'duracion_ciclo_dias')
            ),
            'description': 'Las jornadas extra y regadas adicionales se obtienen dinámicamente del periodo asociado',
            'classes': ('compressed',)
        }),
        ('Auditoría', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )

    def has_add_permission(self, request):
        """No permitir crear registros manualmente - solo por PeriodoPagado"""
        return False

    def has_change_permission(self, request, obj=None):
        """Solo permitir lectura - las modificaciones son solo por eventos"""
        return True  # Solo lectura

    def has_delete_permission(self, request, obj=None):
        """No permitir eliminar registros históricos"""
        return False

    def save_model(self, request, obj, form, change):
        """Los registros se crean automáticamente, no se editan manualmente"""
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class HistorialSueldoAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    list_display = ('empresa', 'cargo', 'sueldo_actual', 'fecha_vigencia', 'motivo', 'created_at')
    list_filter = ('empresa', 'motivo', 'fecha_vigencia', 'created_at')
    search_fields = ('cargo__nombre', 'observaciones')
    readonly_fields = ('created_at', 'updated_at', 'created_by')

    fieldsets = (
        ('Información del Sueldo', {
            'fields': (('cargo', 'fecha_vigencia'), 'motivo'),
            'classes': ('compressed',)
        }),
        ('Montos', {
            'fields': (('sueldo_anterior', 'sueldo_actual'),),
            'description': 'El sueldo anterior se completa automáticamente',
            'classes': ('compressed',)
        }),
        ('Observaciones', {
            'fields': ('observaciones',)
        }),
        ('Auditoría', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
            # Obtener sueldo anterior automáticamente
            sueldo_anterior = HistorialSueldo.objects.filter(
                cargo=obj.cargo,
                fecha_vigencia__lt=obj.fecha_vigencia
            ).order_by('-fecha_vigencia').first()

            if sueldo_anterior:
                obj.sueldo_anterior = sueldo_anterior.sueldo_actual

        super().save_model(request, obj, form, change)


class CuentaBancariaAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    list_display = ('empresa', 'trabajador', 'banco', 'numero_cuenta', 'cci', 'tipo_cuenta', 'es_principal', 'activa')
    list_filter = ('empresa', 'banco', 'tipo_cuenta', 'es_principal', 'activa')
    search_fields = ('trabajador__nombres', 'trabajador__apellidos', 'numero_cuenta')
    readonly_fields = ('created_at', 'updated_at', 'created_by')

    fieldsets = (
        ('Información de la Cuenta', {
            'fields': (('trabajador', 'banco', 'tipo_cuenta'), ('numero_cuenta', 'cci'), ('es_principal', 'activa')),
            'classes': ('compressed',)
        }),
        ('Auditoría', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class PagoIndividualInline(TabularInline):
    """Inline para gestionar pagos individuales desde PeriodoPagado"""
    model = Pago
    extra = 0
    fields = ('fecha_pago', 'monto', 'voucher', 'descripcion', 'observaciones')
    readonly_fields = ()

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        """Aplicar DatePickerWidget a campos de fecha"""
        formfield = super().formfield_for_dbfield(db_field, request, **kwargs)

        if db_field.name == 'fecha_pago':
            formfield.widget = DatePickerWidget()

        return formfield


class EventoPeriodoInline(TabularInline):
    """Inline para gestionar eventos desde la vista de periodo pagado"""
    model = EventoLaboral
    extra = 0
    fields = ('tipo', 'fecha', 'descripcion', 'monto_ajuste', 'nuevo_cargo', 'cantidad_jornadas', 'justificacion', 'nueva_fecha_subida', 'duracion_bono_dias', 'regenera_ciclo')
    readonly_fields = ()

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        """Aplicar DatePickerWidget a campos de fecha"""
        formfield = super().formfield_for_dbfield(db_field, request, **kwargs)

        if db_field.name in ['fecha', 'nueva_fecha_subida']:
            formfield.widget = DatePickerWidget()

        return formfield

    def get_queryset(self, request):
        """Solo mostrar eventos del periodo"""
        qs = super().get_queryset(request)
        return qs.filter(periodo_relacionado__isnull=False)

    # El save_formset se maneja desde PeriodoPagadoAdmin


class PeriodoPagadoAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Administración para PeriodoPagado"""
    list_display = (
        'empresa',
        'trabajador',
        'get_periodo_display',
        'get_estado_pago',
        'get_monto_total_display',
        'get_saldo_pendiente_display',
        'created_at'
    )
    list_filter = [
        'empresa',
        ('fecha_inicio_trabajo', RangeDateFilter),
        ('fecha_fin_trabajo', RangeDateFilter),
        ('trabajador__cargo_actual', RelatedDropdownFilter),
        ('trabajador__estado_laboral', ChoicesDropdownFilter),
    ]
    list_filter_submit = True
    search_fields = ('trabajador__nombres', 'trabajador__apellidos', 'trabajador__dni')

    inlines = [EventoPeriodoInline, PagoIndividualInline]

    fieldsets = (
        ('Información del Trabajador', {
            'fields': ('trabajador',)
        }),
        ('Periodo de Trabajo', {
            'fields': (('fecha_inicio_trabajo', 'fecha_fin_trabajo'),),
            'classes': ('compressed',)
        }),
        ('Información de Días', {
            'fields': (
                'get_dias_trabajados_display',
                'get_dias_descanso_display',
                'get_dias_totales_display',
                'get_validacion_dias_display'
            ),
            'description': 'Cálculo automático de días según periodo y eventos con validación'
        }),
        ('Cálculos de Pago', {
            'fields': (
                'get_sueldo_vigente_display',
                'get_monto_total_display',
                'get_monto_pagado_display',
                'get_saldo_pendiente_display'
            ),
            'classes': ('wide',)
        }),
        ('Información Adicional', {
            'fields': ('observaciones',),
            'classes': ('collapse',)
        })
    )

    readonly_fields = (
        'get_sueldo_vigente_display',
        'get_dias_trabajados_display',
        'get_dias_descanso_display',
        'get_dias_totales_display',
        'get_validacion_dias_display',
        'get_monto_total_display',
        'get_monto_pagado_display',
        'get_saldo_pendiente_display'
    )

    def get_periodo_display(self, obj):
        """Mostrar periodo de trabajo"""
        return f"{obj.fecha_inicio_trabajo.strftime('%d/%m/%Y')} - {obj.fecha_fin_trabajo.strftime('%d/%m/%Y')}"
    get_periodo_display.short_description = "Periodo"

    def get_estado_pago(self, obj):
        """Mostrar estado del pago con colores"""
        saldo = obj.saldo_pendiente
        if saldo <= 0:
            color = "#28a745"  # Verde
            estado = "✓ PAGADO"
        elif obj.monto_pagado > 0:
            color = "#ffc107"  # Amarillo
            estado = "⏳ PARCIAL"
        else:
            color = "#dc3545"  # Rojo
            estado = "❌ PENDIENTE"

        return mark_safe(f'<span style="color: {color}; font-weight: bold;">{estado}</span>')
    get_estado_pago.short_description = "Estado"

    def get_monto_total_display(self, obj):
        """Mostrar monto total a pagar"""
        return f"S/ {obj.monto_total_a_pagar:,.2f}"
    get_monto_total_display.short_description = "Total a Pagar"

    def get_saldo_pendiente_display(self, obj):
        """Mostrar saldo pendiente con color"""
        saldo = obj.saldo_pendiente
        color = "#28a745" if saldo <= 0 else "#dc3545"
        return mark_safe(f'<span style="color: {color}; font-weight: bold;">S/ {saldo:,.2f}</span>')
    get_saldo_pendiente_display.short_description = "Saldo Pendiente"

    def get_monto_pagado_display(self, obj):
        """Mostrar monto ya pagado"""
        return f"S/ {obj.monto_pagado:,.2f}"
    get_monto_pagado_display.short_description = "Monto Pagado"


    def get_sueldo_vigente_display(self, obj):
        """Mostrar sueldo vigente usado"""
        return f"S/ {obj.sueldo_vigente_aplicado:,.2f}"
    get_sueldo_vigente_display.short_description = "Sueldo Vigente"

    def get_dias_trabajados_display(self, obj):
        """Mostrar días trabajados (total vs efectivos)"""
        if obj.dias_trabajados_total != obj.dias_trabajados_efectivos:
            return format_html(
                '<span style="color: #dc3545;">{} días efectivos</span><br>'
                '<small style="color: #6c757d;">(Total configurado: {})</small>',
                obj.dias_trabajados_efectivos,
                obj.dias_trabajados_total
            )
        else:
            return f"{obj.dias_trabajados_total} días"
    get_dias_trabajados_display.short_description = "Días Trabajados"

    def get_validacion_dias_display(self, obj):
        """Mostrar días trabajados totales con validación"""
        validacion = obj.validacion_dias_trabajados
        color = "#28a745" if validacion['coincide'] else "#dc3545"
        icono = "✓" if validacion['coincide'] else "⚠️"

        texto = f"{obj.dias_trabajados_total} días"
        if not validacion['coincide']:
            texto += f" ({validacion['diferencia']:+d})"

        return mark_safe(f'<span style="color: {color}; font-weight: bold;">{icono} {texto}</span>')
    get_dias_trabajados_display.short_description = "Días Trabajados"

    def get_validacion_dias_display(self, obj):
        """Mostrar validación detallada de días"""
        validacion = obj.validacion_dias_trabajados

        # Calcular descuentos por jornadas
        descuentos_jornadas = obj.dias_trabajados_total - obj.dias_trabajados_efectivos

        html = f'''
        <div style="background: #f8f9fa; padding: 10px; border-radius: 5px; border: 1px solid #dee2e6;">
            <strong style="color: #495057;">📊 Validación de Días:</strong><br>
            <span style="color: #6c757d;">
            • Régimen base: {validacion['dias_base_regimen']} días<br>
            • Extensiones por eventos: {validacion['dias_extendidos_eventos']} días<br>
            • Total esperado: {validacion['dias_esperados']} días<br>
            • Período configurado: {validacion['dias_configurados']} días<br>
            '''

        # Mostrar descuentos por jornadas si existen
        if descuentos_jornadas > 0:
            html += f'• Descuentos por jornadas: -{descuentos_jornadas} días<br>'
            html += f'<strong style="color: #dc3545;">• Días efectivos trabajados: {obj.dias_trabajados_efectivos} días</strong><br>'

        html += '</span>'

        if validacion['coincide']:
            html += '<span style="color: #28a745; font-weight: bold;">✓ Validación correcta</span>'
        else:
            html += f'<span style="color: #dc3545; font-weight: bold;">⚠️ Diferencia: {validacion["diferencia"]:+d} días</span>'

        html += '</div>'
        return mark_safe(html)
    get_validacion_dias_display.short_description = "Validación de Días"

    def get_dias_descanso_display(self, obj):
        """Mostrar días de descanso según régimen"""
        return f"{obj.dias_descanso} días"
    get_dias_descanso_display.short_description = "Días de Descanso"

    def get_dias_totales_display(self, obj):
        """Mostrar días totales pagados (trabajados + descanso)"""
        return f"{obj.dias_totales_pagados} días"
    get_dias_totales_display.short_description = "Días Totales Pagados"

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
            obj._created_by = request.user  # Para pasarlo al RegistroTrabajo
        super().save_model(request, obj, form, change)

    def save_formset(self, request, form, formset, change):
        """Manejar los inlines de Pagos y Eventos"""
        instances = formset.save(commit=False)
        periodo = form.instance
        empresa_actual = getattr(request, 'empresa_actual', None)

        # Procesar instancias nuevas o editadas
        for instance in instances:
            if not instance.pk:  # Nuevo objeto
                instance.created_by = request.user

                # Asignar empresa_id si el modelo lo requiere
                if hasattr(instance.__class__, 'empresa') and empresa_actual:
                    instance.empresa = empresa_actual

                # Si es un EventoLaboral, asignar trabajador y periodo
                if instance.__class__.__name__ == 'EventoLaboral':
                    instance.trabajador = periodo.trabajador
                    instance.periodo_relacionado = periodo

            instance.save()

        # IMPORTANTE: Procesar eliminaciones marcadas con checkbox
        for deleted_object in formset.deleted_objects:
            deleted_object.delete()

        formset.save_m2m()


# Registrar todos los modelos en el custom admin site
from apps.autenticacion.admin_site import minerp_admin_site

minerp_admin_site.register(RegimenLaboral, RegimenLaboralAdmin)
minerp_admin_site.register(Cargo, CargoAdmin)
minerp_admin_site.register(Trabajador, TrabajadorAdmin)
minerp_admin_site.register(HistorialSueldo, HistorialSueldoAdmin)
minerp_admin_site.register(PeriodoPagado, PeriodoPagadoAdmin)
minerp_admin_site.register(Pago, PagoAdmin)
minerp_admin_site.register(RegistroTrabajo, RegistroTrabajoAdmin)
minerp_admin_site.register(EventoLaboral, EventoLaboralAdmin)
minerp_admin_site.register(CuentaBancaria, CuentaBancariaAdmin)
