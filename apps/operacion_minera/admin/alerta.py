"""
Admin para el modelo Alerta

FASE 9: Gestión de alertas y notificaciones del sistema
"""
from django.contrib import admin
from unfold.admin import ModelAdmin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from apps.operacion_minera.models import Alerta
from apps.core.admin_mixins import CompactFormMixin
from apps.core.mixins import EmpresaFilterMixin
from apps.operacion_minera.choices import EstadoAlerta, PrioridadAlerta


class AlertaAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para gestión de alertas"""

    list_display = (
        'id',
        'icono_prioridad',
        'titulo_corto',
        'tipo_display',
        'estado_badge',
        'entidad_relacionada',
        'fecha_generacion',
        'dias_sin_resolver',
        'acciones_rapidas',
    )

    list_filter = (
        'estado',
        'prioridad',
        'tipo',
        'auto_descartada',
        'fecha_generacion',
    )

    search_fields = (
        'titulo',
        'descripcion',
        'cuadrilla__codigo',
        'cuadrilla__nombre',
        'frente_trabajo__codigo',
        'frente_trabajo__nombre',
    )

    readonly_fields = (
        'fecha_generacion',
        'fecha_visto',
        'visto_por',
        'fecha_resolucion',
        'auto_descartada',
        'dias_sin_resolver',
        'tiempo_hasta_resolucion',
    )

    fieldsets = (
        ('Información de la Alerta', {
            'fields': (
                'titulo',
                'descripcion',
                'tipo',
                'prioridad',
                'estado',
            )
        }),
        ('Contexto', {
            'fields': (
                'cuadrilla',
                'frente_trabajo',
                'operacion',
            )
        }),
        ('Gestión', {
            'fields': (
                'fecha_generacion',
                'fecha_visto',
                'visto_por',
                'fecha_resolucion',
                'resuelto_por',
                'notas_resolucion',
                'auto_descartada',
            )
        }),
        ('Estadísticas', {
            'fields': (
                'dias_sin_resolver',
                'tiempo_hasta_resolucion',
            ),
            'classes': ('collapse',)
        }),
    )

    def icono_prioridad(self, obj):
        """Icono visual de prioridad"""
        iconos = {
            PrioridadAlerta.CRITICA: '<span style="font-size:20px; color:#dc3545;">⚠️</span>',
            PrioridadAlerta.ALTA: '<span style="font-size:18px; color:#fd7e14;">⚡</span>',
            PrioridadAlerta.MEDIA: '<span style="font-size:16px; color:#ffc107;">⚠</span>',
            PrioridadAlerta.BAJA: '<span style="font-size:14px; color:#6c757d;">ℹ</span>',
        }
        return format_html(iconos.get(obj.prioridad, ''))
    icono_prioridad.short_description = ''

    def titulo_corto(self, obj):
        """Título truncado"""
        if len(obj.titulo) > 60:
            return obj.titulo[:60] + '...'
        return obj.titulo
    titulo_corto.short_description = 'Título'

    def tipo_display(self, obj):
        """Tipo de alerta con color"""
        return format_html(
            '<span style="padding:3px 8px; border-radius:3px; background:#e9ecef; font-size:11px;">{}</span>',
            obj.get_tipo_display()
        )
    tipo_display.short_description = 'Tipo'

    def estado_badge(self, obj):
        """Badge de estado con colores"""
        colores = {
            EstadoAlerta.PENDIENTE: '#ffc107',
            EstadoAlerta.EN_REVISION: '#17a2b8',
            EstadoAlerta.RESUELTA: '#28a745',
            EstadoAlerta.DESCARTADA: '#6c757d',
        }
        color = colores.get(obj.estado, '#6c757d')
        return format_html(
            '<span style="padding:4px 10px; border-radius:4px; background:{}; color:white; font-weight:bold; font-size:11px;">{}</span>',
            color,
            obj.get_estado_display()
        )
    estado_badge.short_description = 'Estado'

    def entidad_relacionada(self, obj):
        """Enlace a la entidad relacionada"""
        if obj.cuadrilla:
            url = reverse('admin:operacion_minera_cuadrilla_change', args=[obj.cuadrilla.id])
            return format_html('<a href="{}" target="_blank">🔧 {}</a>', url, obj.cuadrilla.codigo)
        elif obj.frente_trabajo:
            url = reverse('admin:operacion_minera_frentetrabajo_change', args=[obj.frente_trabajo.id])
            return format_html('<a href="{}" target="_blank">🏗️ {}</a>', url, obj.frente_trabajo.codigo)
        elif obj.operacion:
            url = reverse('admin:operacion_minera_operaciondiaria_change', args=[obj.operacion.id])
            return format_html('<a href="{}" target="_blank">📋 Op #{}</a>', url, obj.operacion.id)
        return '-'
    entidad_relacionada.short_description = 'Relacionado'

    def dias_sin_resolver(self, obj):
        """Días transcurridos sin resolver"""
        if not obj.pk:  # Objeto nuevo, aún no guardado
            return '-'

        dias = obj.dias_sin_resolver
        if dias == 0:
            return '-'

        color = '#28a745' if dias <= 3 else '#ffc107' if dias <= 7 else '#dc3545'
        return format_html(
            '<span style="color:{}; font-weight:bold;">{} días</span>',
            color,
            dias
        )
    dias_sin_resolver.short_description = 'Sin Resolver'

    def tiempo_hasta_resolucion(self, obj):
        """Tiempo que tomó resolver la alerta"""
        if not obj.pk:  # Objeto nuevo, aún no guardado
            return '-'

        if not obj.fecha_resolucion:
            return 'No resuelta'

        delta = obj.fecha_resolucion - obj.fecha_generacion
        horas = delta.total_seconds() / 3600

        if horas < 24:
            return f"{horas:.1f} horas"
        else:
            dias = horas / 24
            return f"{dias:.1f} días"
    tiempo_hasta_resolucion.short_description = 'Tiempo de Resolución'

    def acciones_rapidas(self, obj):
        """Botones de acciones rápidas"""
        if obj.estado in [EstadoAlerta.RESUELTA, EstadoAlerta.DESCARTADA]:
            return format_html('<span style="color:#6c757d;">✓ Finalizada</span>')

        return format_html(
            '<a class="button" href="#" onclick="return false;" style="padding:5px 10px; background:#28a745; color:white; border-radius:3px; text-decoration:none; font-size:11px;">✓ Resolver</a> '
            '<a class="button" href="#" onclick="return false;" style="padding:5px 10px; background:#6c757d; color:white; border-radius:3px; text-decoration:none; font-size:11px;">✗ Descartar</a>'
        )
    acciones_rapidas.short_description = 'Acciones'

    def get_queryset(self, request):
        """Optimizar queries"""
        qs = super().get_queryset(request)
        return qs.select_related(
            'cuadrilla',
            'frente_trabajo',
            'operacion',
            'visto_por',
            'resuelto_por'
        )

    def save_model(self, request, obj, form, change):
        """Auto-asignar usuario al marcar como vista o resuelta"""
        if change:
            # Si se está marcando como EN_REVISION y no tiene visto_por
            if obj.estado == EstadoAlerta.EN_REVISION and not obj.visto_por:
                obj.fecha_visto = timezone.now()
                obj.visto_por = request.user

            # Si se está resolviendo y no tiene resuelto_por
            if obj.estado in [EstadoAlerta.RESUELTA, EstadoAlerta.DESCARTADA] and not obj.resuelto_por:
                obj.fecha_resolucion = timezone.now()
                obj.resuelto_por = request.user

        super().save_model(request, obj, form, change)

    class Media:
        css = {
            'all': ('admin/css/changelists.css',)
        }
