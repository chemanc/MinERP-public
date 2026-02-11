"""
Admin para modelos de Frentes de Trabajo
"""
from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline
from django.db.models import Q, Count
from django.utils.html import format_html
from apps.operacion_minera.models import (
    FrenteTrabajo,
    SupervisorFrenteTrabajo,
    CruceVeta,
)
from apps.core.admin_mixins import CompactFormMixin
from apps.core.mixins import EmpresaFilterMixin


class SupervisorFrenteTrabajoInline(TabularInline):
    """Inline para supervisores del frente"""
    model = SupervisorFrenteTrabajo
    extra = 0
    fields = [
        'supervisor',
        'tipo_supervision',
        'fecha_inicio',
        'fecha_fin',
        'observaciones',
    ]
    autocomplete_fields = ['supervisor']
    tab = True


class CruceVetaInline(TabularInline):
    """Inline para cruces de veta desde cruceros"""
    model = CruceVeta
    fk_name = 'crucero'
    extra = 0
    fields = [
        'veta',
        'metros_avance_al_cruce',
        'fecha_cruce',
        'potencia_inicial',
        'observaciones',
    ]
    autocomplete_fields = ['veta']
    tab = True

    def get_queryset(self, request):
        """Solo mostrar para frentes tipo CRUCERO"""
        qs = super().get_queryset(request)
        return qs.select_related('veta', 'crucero')


class FrenteTrabajoAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para gestión de frentes de trabajo"""

    list_display = [
        'codigo',
        'nombre',
        'tipo_frente',
        'veta_display',
        'labor',
        'estado',
        'avance_metros_lineales',
        'nivel_actual_msnm',
        'supervisor_actual',
    ]

    list_filter = [
        'tipo_frente',
        'estado',
        'labor',
        'veta',
        'fecha_inicio',
    ]

    search_fields = [
        'codigo',
        'nombre',
        'labor__nombre',
        'labor__codigo',
        'veta__nombre',
        'veta__codigo',
    ]

    autocomplete_fields = [
        'labor',
        'veta',
        'frente_padre',
    ]

    readonly_fields = [
        'nivel_actual_msnm',
        'fecha_creacion',
        'ultima_actualizacion',
        'supervisor_actual',
        'total_operaciones',
        'produccion_acumulada',
    ]

    fieldsets = (
        ('Identificación', {
            'fields': (('codigo', 'nombre', 'tipo_frente'), ('labor', 'veta', 'frente_padre')),
            'description': 'Cruceros NO deben tener veta asignada',
            'classes': ['tab'],
        }),
        ('Datos Técnicos', {
            'fields': (
                ('angulo_rampa', 'avance_metros_lineales'),
                ('avance_vertical_metros', 'nivel_actual_msnm'),
            ),
            'description': 'El nivel actual se calcula automáticamente: nivel_acceso + avance_vertical',
            'classes': ['tab'],
        }),
        ('Estado y Supervisión', {
            'fields': (
                ('estado', 'fecha_inicio', 'fecha_cierre'),
                'motivo_cierre',
                'supervisor_actual',
            ),
            'classes': ['tab'],
        }),
        ('Estadísticas y Observaciones', {
            'fields': (
                'total_operaciones',
                'produccion_acumulada',
                'observaciones',
            ),
            'classes': ['tab'],
        }),
        ('Metadatos', {
            'fields': (
                'fecha_creacion',
                'ultima_actualizacion',
            ),
            'classes': ('collapse',)
        }),
    )

    inlines = [SupervisorFrenteTrabajoInline, CruceVetaInline]

    actions = [
        'marcar_activo',
        'marcar_suspendido',
        'marcar_cerrado',
        'calcular_nivel_actual',
    ]

    def get_queryset(self, request):
        """Optimizar consultas"""
        qs = super().get_queryset(request)
        return qs.select_related(
            'labor',
            'veta',
            'frente_padre',
        ).prefetch_related(
            'supervisores',
        )

    def veta_display(self, obj):
        """Muestra veta o 'CRUCERO'"""
        if obj.tipo_frente == 'CRUCERO':
            return format_html('<span style="color: #999; font-style: italic;">Estéril</span>')
        return obj.veta.nombre if obj.veta else '-'
    veta_display.short_description = 'Veta'

    def supervisor_actual(self, obj):
        """Supervisor vigente actualmente"""
        supervisor_vigente = obj.supervisores.filter(
            fecha_fin__isnull=True
        ).select_related('supervisor').first()

        if supervisor_vigente:
            tipo_icon = {
                'PRINCIPAL': '👤',
                'ASISTENTE': '🤝',
                'EVENTUAL': '⏱️',
            }.get(supervisor_vigente.tipo_supervision, '')

            return format_html(
                '{} {} ({})',
                tipo_icon,
                supervisor_vigente.supervisor.nombre_completo,
                supervisor_vigente.get_tipo_supervision_display()
            )
        return format_html('<span style="color: #999;">Sin supervisor</span>')
    supervisor_actual.short_description = 'Supervisor Actual'

    def total_operaciones(self, obj):
        """Total de operaciones diarias registradas (placeholder)"""
        # Se implementará cuando exista el modelo OperacionDiaria
        return '-'
    total_operaciones.short_description = 'Operaciones Registradas'

    def produccion_acumulada(self, obj):
        """Producción total acumulada (placeholder)"""
        # Se implementará cuando exista el modelo OperacionDiaria
        return '-'
    produccion_acumulada.short_description = 'Producción Acumulada (TN)'

    def marcar_activo(self, request, queryset):
        """Marca frentes como activos"""
        updated = queryset.update(estado='ACTIVO')
        self.message_user(request, f'{updated} frente(s) marcado(s) como activo(s)')
    marcar_activo.short_description = "Marcar como Activo"

    def marcar_suspendido(self, request, queryset):
        """Marca frentes como suspendidos"""
        updated = queryset.update(estado='SUSPENDIDO')
        self.message_user(request, f'{updated} frente(s) marcado(s) como suspendido(s)')
    marcar_suspendido.short_description = "Marcar como Suspendido"

    def marcar_cerrado(self, request, queryset):
        """Marca frentes como cerrados"""
        updated = queryset.update(estado='CERRADO')
        self.message_user(request, f'{updated} frente(s) marcado(s) como cerrado(s)')
    marcar_cerrado.short_description = "Marcar como Cerrado"

    def calcular_nivel_actual(self, request, queryset):
        """Recalcula nivel actual desde labor y avance vertical"""
        for frente in queryset:
            frente.save()  # El save() recalcula nivel_actual_msnm
        self.message_user(request, f'Nivel actual recalculado para {queryset.count()} frente(s)')
    calcular_nivel_actual.short_description = "Recalcular Nivel Actual (msnm)"

    def get_inline_instances(self, request, obj=None):
        """Solo mostrar inline de cruces si es un crucero"""
        inlines = super().get_inline_instances(request, obj)

        if obj and obj.tipo_frente != 'CRUCERO':
            # Filtrar el inline de CruceVeta si no es crucero
            inlines = [inline for inline in inlines if not isinstance(inline, CruceVetaInline)]

        return inlines


class SupervisorFrenteTrabajoAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para supervisión de frentes (standalone)"""

    list_display = [
        'frente_trabajo',
        'supervisor',
        'tipo_supervision',
        'fecha_inicio',
        'fecha_fin',
        'vigente',
    ]

    list_filter = [
        'tipo_supervision',
        'fecha_inicio',
        'fecha_fin',
        'frente_trabajo__estado',
    ]

    search_fields = [
        'frente_trabajo__codigo',
        'frente_trabajo__nombre',
        'supervisor__nombres',
        'supervisor__apellidos',
    ]

    autocomplete_fields = [
        'frente_trabajo',
        'supervisor',
    ]

    readonly_fields = [
        'fecha_creacion',
        'vigente',
    ]

    fieldsets = (
        ('Asignación', {
            'fields': (('frente_trabajo', 'supervisor', 'tipo_supervision'),),
            'classes': ('compressed',)
        }),
        ('Vigencia', {
            'fields': (('fecha_inicio', 'fecha_fin', 'vigente'),),
            'classes': ('compressed',)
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
        """Indica si la supervisión está vigente"""
        if obj.fecha_fin is None:
            return format_html('<span style="color: green; font-weight: bold;">✓ VIGENTE</span>')
        return format_html('<span style="color: #999;">Finalizada</span>')
    vigente.short_description = 'Estado'

    def get_queryset(self, request):
        """Optimizar consultas"""
        qs = super().get_queryset(request)
        return qs.select_related('frente_trabajo', 'supervisor')


class CruceVetaAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para cruces de veta"""

    list_display = [
        'crucero',
        'veta',
        'fecha_cruce',
        'metros_avance_al_cruce',
        'potencia_inicial',
        'frentes_generados_count',
    ]

    list_filter = [
        'fecha_cruce',
        'veta',
        'crucero__labor',
    ]

    search_fields = [
        'crucero__codigo',
        'crucero__nombre',
        'veta__codigo',
        'veta__nombre',
    ]

    autocomplete_fields = [
        'crucero',
        'veta',
    ]

    filter_horizontal = ['frentes_generados']

    readonly_fields = [
        'fecha_creacion',
        'frentes_generados_count',
    ]

    fieldsets = (
        ('Cruce', {
            'fields': (('crucero', 'veta', 'fecha_cruce'),),
            'classes': ('compressed',)
        }),
        ('Datos Técnicos', {
            'fields': (('metros_avance_al_cruce', 'potencia_inicial'),),
            'description': 'Metros de avance del crucero al momento de encontrar la veta',
            'classes': ('compressed',)
        }),
        ('Frentes Derivados', {
            'fields': (
                'frentes_generados',
                'frentes_generados_count',
            ),
            'description': 'Frentes creados tras descubrir esta veta (ej: izquierda, derecha, chimenea)'
        }),
        ('Observaciones', {
            'fields': ('observaciones',),
        }),
        ('Metadatos', {
            'fields': ('fecha_creacion',),
            'classes': ('collapse',)
        }),
    )

    def frentes_generados_count(self, obj):
        """Cantidad de frentes generados desde este cruce"""
        count = obj.frentes_generados.count()
        if count == 0:
            return format_html('<span style="color: #999;">Ninguno</span>')
        return format_html('<span style="color: green; font-weight: bold;">{} frente(s)</span>', count)
    frentes_generados_count.short_description = 'Frentes Generados'

    def get_queryset(self, request):
        """Optimizar consultas"""
        qs = super().get_queryset(request)
        return qs.select_related(
            'crucero',
            'veta',
        ).prefetch_related('frentes_generados')
