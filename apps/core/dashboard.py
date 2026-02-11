"""
Dashboard callback para el admin principal de MinERP
Proporciona KPIs y datos estadísticos para el template admin/index.html
"""
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta, date
from apps.personal.models import Trabajador
from apps.finanzas.models import Socio
from apps.operacion_minera.models import OperacionDiaria, Alerta


def obtener_trabajadores_proximos_pago(empresa=None):
    """
    Retorna trabajadores activos que requieren pago en los próximos 5 días.

    Criterio: 5 días antes de fecha_inicio_descanso proyectada

    Args:
        empresa: Empresa para filtrar trabajadores (None = todos)

    Returns:
        List[dict]: Lista de trabajadores con información de pago
    """
    hoy = date.today()
    fecha_alerta = hoy + timedelta(days=5)  # Alertar 5 días antes

    # Filtrar trabajadores activos
    trabajadores = Trabajador.objects.filter(estado_laboral='ACTIVO')
    if empresa:
        trabajadores = trabajadores.filter(empresa=empresa)

    trabajadores_alerta = []

    for trabajador in trabajadores:
        # Obtener fechas proyectadas
        fechas = trabajador.get_fechas_proyectadas()

        if not fechas:
            continue

        fecha_pago = fechas['proximo_pago_proyectado']  # fecha_inicio_descanso

        # Verificar si está en ventana de alerta (hoy <= fecha_pago <= hoy+5)
        if hoy <= fecha_pago <= fecha_alerta:
            dias_faltantes = (fecha_pago - hoy).days

            trabajadores_alerta.append({
                'trabajador': trabajador,
                'fecha_pago': fecha_pago,
                'dias_faltantes': dias_faltantes,
                'url_crear_periodo': f'/admin/personal/periodopagado/add/?trabajador={trabajador.pk}'
            })

    # Ordenar por días faltantes (más urgente primero)
    trabajadores_alerta.sort(key=lambda x: x['dias_faltantes'])

    return trabajadores_alerta


def dashboard_callback(request, context):
    """
    Función callback para agregar datos personalizados al dashboard principal

    Args:
        request: HttpRequest object
        context: Dict con variables de contexto del admin

    Returns:
        Dict con variables adicionales para el template
    """
    # Fecha actual y rangos
    today = timezone.now().date()
    mes_actual = today.month
    año_actual = today.year
    hace_30_dias = today - timedelta(days=30)

    # Obtener empresa actual (puede ser None si es superadmin en modo "Todas")
    empresa_actual = getattr(request, 'empresa_actual', None)

    # ========== KPI Cards ==========

    # Base querysets con filtrado por empresa (solo modelos que ya tienen campo empresa)
    if empresa_actual:
        # Personal ya tiene campo empresa
        trabajadores_qs = Trabajador.objects.filter(empresa=empresa_actual)

        # Finanzas, Monetario y Operación Minera: filtrar solo si tienen campo empresa
        socios_qs = Socio.objects.filter(empresa=empresa_actual) if hasattr(Socio, 'empresa') else Socio.objects.all()
        operaciones_qs = OperacionDiaria.objects.filter(empresa=empresa_actual) if hasattr(OperacionDiaria, 'empresa') else OperacionDiaria.objects.all()
        alertas_qs = Alerta.objects.filter(empresa=empresa_actual) if hasattr(Alerta, 'empresa') else Alerta.objects.all()
    else:
        # Superadmin en modo "Todas": sin filtro de empresa
        trabajadores_qs = Trabajador.objects.all()
        socios_qs = Socio.objects.all()
        operaciones_qs = OperacionDiaria.objects.all()
        alertas_qs = Alerta.objects.all()

    # Trabajadores activos
    trabajadores_activos = trabajadores_qs.filter(estado_laboral='ACTIVO').count()

    # Socios activos
    socios_activos = socios_qs.filter(activo=True, estado_socio='ACTIVO').count()

    # Operaciones del mes
    operaciones_mes = operaciones_qs.filter(
        fecha__month=mes_actual,
        fecha__year=año_actual
    ).count()

    # Alertas pendientes
    alertas_pendientes = alertas_qs.filter(
        estado='PENDIENTE',
        auto_descartada=False
    ).count()

    # ========== Producción Mensual (últimos 6 meses) ==========
    produccion_mensual = []
    for i in range(5, -1, -1):  # Últimos 6 meses
        mes = (today.month - i) % 12 or 12
        año = año_actual if today.month - i > 0 else año_actual - 1

        produccion = operaciones_qs.filter(
            fecha__month=mes,
            fecha__year=año
        ).aggregate(
            total_mineral=Sum('toneladas_mineral'),
            total_desmonte=Sum('toneladas_desmonte')
        )

        produccion_mensual.append({
            'mes': f"{mes:02d}/{año}",
            'mineral': float(produccion['total_mineral'] or 0),
            'desmonte': float(produccion['total_desmonte'] or 0)
        })

    # ========== Actividad Reciente ==========

    # Últimas 5 operaciones (filtradas por empresa)
    ultimas_operaciones = operaciones_qs.select_related(
        'cuadrilla', 'frente_trabajo', 'veta'
    ).order_by('-fecha', '-id')[:5]

    # Últimas 5 alertas (filtradas por empresa)
    ultimas_alertas = alertas_qs.select_related(
        'cuadrilla', 'frente_trabajo'
    ).filter(auto_descartada=False).order_by('-fecha_generacion')[:5]

    # ========== Alertas de Pago Próximo ==========
    trabajadores_proximos_pago = obtener_trabajadores_proximos_pago(empresa=empresa_actual)

    # ========== Agregar al contexto ==========
    context.update({
        # KPIs
        'kpi_trabajadores_activos': trabajadores_activos,
        'kpi_socios_activos': socios_activos,
        'kpi_operaciones_mes': operaciones_mes,
        'kpi_alertas_pendientes': alertas_pendientes,
        'kpi_pagos_pendientes': len(trabajadores_proximos_pago),  # Nuevo KPI

        # Gráficos
        'produccion_mensual_data': produccion_mensual,

        # Actividad reciente
        'ultimas_operaciones': ultimas_operaciones,
        'ultimas_alertas': ultimas_alertas,

        # Alertas de pago
        'trabajadores_proximos_pago': trabajadores_proximos_pago,

        # Metadatos
        'dashboard_fecha': today,
        'mes_actual_nombre': today.strftime('%B %Y'),
    })

    return context
