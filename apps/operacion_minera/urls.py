"""
URLs del módulo Operación Minera
"""
from django.urls import path
from apps.operacion_minera import views, reports

app_name = 'operacion_minera'

urlpatterns = [
    # Dashboards
    path('dashboard/', views.dashboard_operaciones, name='dashboard'),
    path('dashboard/cuadrillas/', views.dashboard_cuadrillas, name='dashboard_cuadrillas'),
    path('dashboard/frentes/', views.dashboard_frentes, name='dashboard_frentes'),
    path('dashboard/vetas/', views.dashboard_vetas, name='dashboard_vetas'),

    # Reportes PDF
    path('reportes/produccion-diaria/', reports.reporte_produccion_diaria_pdf, name='reporte_produccion_diaria'),
    path('reportes/produccion-mensual/', reports.reporte_produccion_mensual_pdf, name='reporte_produccion_mensual'),

    # FASE 6: Timeline y Calendario
    path('timeline/cuadrillas/', views.timeline_cuadrillas, name='timeline_cuadrillas'),
    path('calendario/operaciones/', views.calendario_operaciones, name='calendario_operaciones'),

    # API Endpoints para FullCalendar
    path('api/eventos-cuadrillas/', views.api_eventos_cuadrillas, name='api_eventos_cuadrillas'),
    path('api/eventos-operaciones/', views.api_eventos_operaciones, name='api_eventos_operaciones'),

    # FASE 7: Árbol Jerárquico
    path('arbol/frentes/', views.arbol_frentes, name='arbol_frentes'),
    path('api/arbol-frentes/', views.api_arbol_frentes, name='api_arbol_frentes'),

    # FASE 9: Centro de Notificaciones
    path('notificaciones/', views.centro_notificaciones, name='centro_notificaciones'),
]
