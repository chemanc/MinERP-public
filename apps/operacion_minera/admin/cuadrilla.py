"""
Admin para modelos de Cuadrillas
"""
from django.contrib import admin
from unfold.admin import ModelAdmin
from django.utils.html import format_html
from apps.operacion_minera.models import (
    Cuadrilla,
    HistorialIntegrantesCuadrilla,
    HistorialTurnoCuadrilla,
    CalendarioCuadrilla,
)
from apps.core.admin_mixins import CompactFormMixin
from apps.core.mixins import EmpresaFilterMixin


class HistorialIntegrantesCuadrillaInline(admin.TabularInline):
    """Inline para integrantes de la cuadrilla"""
    model = HistorialIntegrantesCuadrilla
    extra = 0
    fields = [
        'trabajador',
        'tipo_integrante',
        'fecha_inicio',
        'fecha_fin',
        'motivo_salida',
        'observaciones',
    ]
    autocomplete_fields = ['trabajador']


class HistorialTurnoCuadrillaInline(admin.TabularInline):
    """Inline para historial de turnos"""
    model = HistorialTurnoCuadrilla
    extra = 0
    fields = [
        'turno_anterior',
        'turno_nuevo',
        'fecha_cambio',
        'observaciones',
    ]


class CuadrillaAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para gestión de cuadrillas"""

    list_display = [
        'codigo',
        'nombre',
        'turno_actual',
        'estado_display',
        'composicion_display',
        'frente_actual',
        'dias_en_turno',
    ]

    list_filter = [
        'activa',
        'turno_actual',
        'fecha_formacion',
    ]

    search_fields = [
        'codigo',
        'nombre',
    ]

    readonly_fields = [
        'fecha_creacion',
        'ultima_actualizacion',
        'composicion_display',
        'frente_actual',
        'dias_en_turno',
    ]

    fieldsets = (
        ('Información Básica', {
            'fields': (
                'codigo',
                'nombre',
            )
        }),
        ('Estado', {
            'fields': (
                'activa',
                'fecha_formacion',
                'fecha_disolucion',
                'motivo_disolucion',
            )
        }),
        ('Turno', {
            'fields': (
                'turno_actual',
                'dias_en_turno',
            )
        }),
        ('Estado Actual', {
            'fields': (
                'composicion_display',
                'frente_actual',
            ),
            'classes': ('collapse',)
        }),
        ('Observaciones', {
            'fields': ('observaciones',),
        }),
        ('Metadatos', {
            'fields': (
                'fecha_creacion',
                'ultima_actualizacion',
            ),
            'classes': ('collapse',)
        }),
    )

    inlines = [HistorialIntegrantesCuadrillaInline, HistorialTurnoCuadrillaInline]

    actions = [
        'marcar_activa',
        'marcar_inactiva',
        'cambiar_turno_dia',
        'cambiar_turno_noche',
    ]

    def get_queryset(self, request):
        """Optimizar consultas"""
        qs = super().get_queryset(request)
        return qs.prefetch_related('historial_integrantes', 'historial_turnos')

    def estado_display(self, obj):
        """Display del estado con color"""
        if obj.activa:
            return format_html('<span style="color: green; font-weight: bold;">✓ ACTIVA</span>')
        return format_html('<span style="color: #999;">● INACTIVA</span>')
    estado_display.short_description = 'Estado'

    def composicion_display(self, obj):
        """Muestra la composición actual de la cuadrilla"""
        composicion = obj.composicion_actual

        html = '<ul style="margin: 0; padding-left: 20px;">'

        # Perforista
        if composicion['perforista']:
            trabajador = composicion['perforista'].trabajador
            html += f'<li><strong>Perforista:</strong> {trabajador.nombre_completo}</li>'
        else:
            html += '<li><strong>Perforista:</strong> <span style="color: red;">FALTA</span></li>'

        # Ayudante
        if composicion['ayudante']:
            trabajador = composicion['ayudante'].trabajador
            html += f'<li><strong>Ayudante:</strong> {trabajador.nombre_completo}</li>'
        else:
            html += '<li><strong>Ayudante:</strong> <span style="color: red;">FALTA</span></li>'

        # Peones
        peones = composicion['peones']
        if len(peones) == 2:
            html += '<li><strong>Peones:</strong><ul>'
            for peon in peones:
                html += f'<li>{peon.trabajador.nombre_completo}</li>'
            html += '</ul></li>'
        else:
            html += f'<li><strong>Peones:</strong> <span style="color: red;">FALTAN {2 - len(peones)}</span></li>'

        html += '</ul>'

        # Estado de completitud
        if composicion['completa']:
            html += '<div style="color: green; font-weight: bold; margin-top: 10px;">✓ Composición Completa</div>'
        else:
            html += '<div style="color: red; font-weight: bold; margin-top: 10px;">✗ Composición Incompleta</div>'

        return format_html(html)
    composicion_display.short_description = 'Composición Actual'

    def dias_en_turno(self, obj):
        """Días que lleva en el turno actual"""
        dias = obj.dias_en_turno_actual

        if dias >= 10:
            color = 'red'
            mensaje = f'{dias} días (debe rotar)'
        elif dias >= 7:
            color = 'orange'
            mensaje = f'{dias} días (próximo a rotar)'
        else:
            color = 'green'
            mensaje = f'{dias} días'

        return format_html(f'<span style="color: {color};">{mensaje}</span>')
    dias_en_turno.short_description = 'Días en Turno Actual'

    def marcar_activa(self, request, queryset):
        """Marca cuadrillas como activas"""
        updated = queryset.update(activa=True)
        self.message_user(request, f'{updated} cuadrilla(s) marcada(s) como activa(s)')
    marcar_activa.short_description = "Marcar como Activa"

    def marcar_inactiva(self, request, queryset):
        """Marca cuadrillas como inactivas"""
        from django.utils import timezone
        hoy = timezone.now().date()

        for cuadrilla in queryset:
            cuadrilla.activa = False
            if not cuadrilla.fecha_disolucion:
                cuadrilla.fecha_disolucion = hoy
            if not cuadrilla.motivo_disolucion:
                cuadrilla.motivo_disolucion = 'Marcada manualmente como inactiva'
            cuadrilla.save()

        self.message_user(request, f'{queryset.count()} cuadrilla(s) marcada(s) como inactiva(s)')
    marcar_inactiva.short_description = "Marcar como Inactiva"

    def cambiar_turno_dia(self, request, queryset):
        """Cambia el turno a DÍA y registra el cambio"""
        from django.utils import timezone
        hoy = timezone.now().date()

        for cuadrilla in queryset:
            if cuadrilla.turno_actual != 'DIA':
                # Crear historial
                HistorialTurnoCuadrilla.objects.create(
                    cuadrilla=cuadrilla,
                    turno_anterior=cuadrilla.turno_actual,
                    turno_nuevo='DIA',
                    fecha_cambio=hoy,
                    observaciones='Cambio manual desde admin'
                )
                # El signal actualizará automáticamente cuadrilla.turno_actual

        self.message_user(request, f'{queryset.count()} cuadrilla(s) cambiada(s) a turno DÍA')
    cambiar_turno_dia.short_description = "Cambiar a Turno DÍA"

    def cambiar_turno_noche(self, request, queryset):
        """Cambia el turno a NOCHE y registra el cambio"""
        from django.utils import timezone
        hoy = timezone.now().date()

        for cuadrilla in queryset:
            if cuadrilla.turno_actual != 'NOCHE':
                # Crear historial
                HistorialTurnoCuadrilla.objects.create(
                    cuadrilla=cuadrilla,
                    turno_anterior=cuadrilla.turno_actual,
                    turno_nuevo='NOCHE',
                    fecha_cambio=hoy,
                    observaciones='Cambio manual desde admin'
                )
                # El signal actualizará automáticamente cuadrilla.turno_actual

        self.message_user(request, f'{queryset.count()} cuadrilla(s) cambiada(s) a turno NOCHE')
    cambiar_turno_noche.short_description = "Cambiar a Turno NOCHE"


class HistorialIntegrantesCuadrillaAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para historial de integrantes (standalone)"""

    list_display = [
        'cuadrilla',
        'trabajador',
        'tipo_integrante',
        'fecha_inicio',
        'fecha_fin',
        'vigente',
    ]

    list_filter = [
        'tipo_integrante',
        'fecha_inicio',
        'fecha_fin',
        'motivo_salida',
    ]

    search_fields = [
        'cuadrilla__codigo',
        'cuadrilla__nombre',
        'trabajador__nombres',
        'trabajador__apellidos',
    ]

    autocomplete_fields = [
        'cuadrilla',
        'trabajador',
    ]

    readonly_fields = [
        'fecha_creacion',
        'vigente',
    ]

    fieldsets = (
        ('Asignación', {
            'fields': (
                'cuadrilla',
                'trabajador',
                'tipo_integrante',
            )
        }),
        ('Vigencia', {
            'fields': (
                'fecha_inicio',
                'fecha_fin',
                'motivo_salida',
                'vigente',
            )
        }),
        ('Observaciones', {
            'fields': ('observaciones',),
        }),
        ('Metadatos', {
            'fields': ('fecha_creacion',),
            'classes': ('collapse',)
        }),
    )

    def vigente(self, obj):
        """Indica si el integrante está actualmente en la cuadrilla"""
        if obj.esta_activo:
            return format_html('<span style="color: green; font-weight: bold;">✓ ACTIVO</span>')
        return format_html('<span style="color: #999;">Finalizado</span>')
    vigente.short_description = 'Estado'

    def get_queryset(self, request):
        """Optimizar consultas"""
        qs = super().get_queryset(request)
        return qs.select_related('cuadrilla', 'trabajador')


class HistorialTurnoCuadrillaAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para historial de turnos"""

    list_display = [
        'cuadrilla',
        'turno_anterior',
        'turno_nuevo',
        'fecha_cambio',
    ]

    list_filter = [
        'turno_anterior',
        'turno_nuevo',
        'fecha_cambio',
    ]

    search_fields = [
        'cuadrilla__codigo',
        'cuadrilla__nombre',
    ]

    autocomplete_fields = ['cuadrilla']

    readonly_fields = ['fecha_creacion']

    fieldsets = (
        ('Cambio de Turno', {
            'fields': (
                'cuadrilla',
                'turno_anterior',
                'turno_nuevo',
                'fecha_cambio',
            )
        }),
        ('Observaciones', {
            'fields': ('observaciones',),
        }),
        ('Metadatos', {
            'fields': ('fecha_creacion',),
            'classes': ('collapse',)
        }),
    )

    def get_queryset(self, request):
        """Optimizar consultas"""
        qs = super().get_queryset(request)
        return qs.select_related('cuadrilla')


class CalendarioCuadrillaAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para calendario de asignaciones"""

    list_display = [
        'fecha',
        'turno',
        'cuadrilla',
        'frente_trabajo',
        'estado',
    ]

    list_filter = [
        'fecha',
        'turno',
        'estado',
        'cuadrilla__activa',
    ]

    search_fields = [
        'cuadrilla__codigo',
        'cuadrilla__nombre',
        'frente_trabajo__codigo',
        'frente_trabajo__nombre',
    ]

    autocomplete_fields = [
        'cuadrilla',
        'frente_trabajo',
    ]

    readonly_fields = [
        'fecha_creacion',
        'ultima_actualizacion',
    ]

    fieldsets = (
        ('Asignación', {
            'fields': (
                'fecha',
                'turno',
                'cuadrilla',
                'frente_trabajo',
            )
        }),
        ('Estado', {
            'fields': (
                'estado',
                'observaciones',
            )
        }),
        ('Metadatos', {
            'fields': (
                'fecha_creacion',
                'ultima_actualizacion',
            ),
            'classes': ('collapse',)
        }),
    )

    date_hierarchy = 'fecha'

    def get_queryset(self, request):
        """Optimizar consultas"""
        qs = super().get_queryset(request)
        return qs.select_related('cuadrilla', 'frente_trabajo')
