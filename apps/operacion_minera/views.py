"""
Vistas para Dashboard y Reportes de Operación Minera
"""
from django.shortcuts import render
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum, Avg, Count, Q
from django.utils import timezone
from django.http import JsonResponse
from datetime import timedelta, datetime
from apps.operacion_minera.models import (
    OperacionDiaria,
    Cuadrilla,
    FrenteTrabajo,
    Veta,
    Labor,
)


@staff_member_required
def dashboard_operaciones(request):
    """
    Dashboard principal de operaciones mineras con KPIs y gráficos
    """
    hoy = timezone.now().date()
    hace_30_dias = hoy - timedelta(days=30)
    hace_7_dias = hoy - timedelta(days=7)

    # ==========================================
    # KPIs PRINCIPALES
    # ==========================================

    # Producción Hoy
    produccion_hoy = OperacionDiaria.objects.filter(fecha=hoy).aggregate(
        mineral=Sum('toneladas_mineral'),
        desmonte=Sum('toneladas_desmonte'),
        avance=Sum('avance_metros_lineales'),
    )

    # Producción Semanal (últimos 7 días)
    produccion_semanal = OperacionDiaria.objects.filter(
        fecha__gte=hace_7_dias, fecha__lte=hoy
    ).aggregate(
        mineral=Sum('toneladas_mineral'),
        desmonte=Sum('toneladas_desmonte'),
        avance=Sum('avance_metros_lineales'),
    )

    # Producción Mensual (últimos 30 días)
    produccion_mensual = OperacionDiaria.objects.filter(
        fecha__gte=hace_30_dias, fecha__lte=hoy
    ).aggregate(
        mineral=Sum('toneladas_mineral'),
        desmonte=Sum('toneladas_desmonte'),
        avance=Sum('avance_metros_lineales'),
    )

    # Número de operaciones registradas
    operaciones_hoy = OperacionDiaria.objects.filter(fecha=hoy).count()
    operaciones_semana = OperacionDiaria.objects.filter(
        fecha__gte=hace_7_dias, fecha__lte=hoy
    ).count()

    # Cuadrillas activas vs inactivas
    cuadrillas_activas = Cuadrilla.objects.filter(activa=True).count()
    cuadrillas_inactivas = Cuadrilla.objects.filter(activa=False).count()

    # Frentes activos por labor
    frentes_activos = FrenteTrabajo.objects.filter(estado='ACTIVO').count()
    frentes_por_labor = Labor.objects.annotate(
        frentes_activos=Count(
            'frentes',
            filter=Q(frentes__estado='ACTIVO')
        )
    ).values('nombre', 'frentes_activos')

    # Vetas en explotación
    vetas_activas = Veta.objects.filter(estado='ACTIVO').count()

    # ==========================================
    # DATOS PARA GRÁFICOS
    # ==========================================

    # Producción por veta (últimos 30 días)
    produccion_por_veta = OperacionDiaria.objects.filter(
        fecha__gte=hace_30_dias,
        veta__isnull=False
    ).values(
        'veta__codigo', 'veta__nombre'
    ).annotate(
        total_mineral=Sum('toneladas_mineral'),
        total_desmonte=Sum('toneladas_desmonte')
    ).order_by('-total_mineral')[:10]  # Top 10 vetas

    # Avance por frente (últimos 30 días)
    avance_por_frente = OperacionDiaria.objects.filter(
        fecha__gte=hace_30_dias
    ).values(
        'frente_trabajo__codigo', 'frente_trabajo__nombre'
    ).annotate(
        total_avance=Sum('avance_metros_lineales')
    ).order_by('-total_avance')[:10]  # Top 10 frentes

    # Rendimiento por cuadrilla (TN/día - últimos 30 días)
    rendimiento_cuadrillas = OperacionDiaria.objects.filter(
        fecha__gte=hace_30_dias
    ).values(
        'cuadrilla__codigo', 'cuadrilla__nombre'
    ).annotate(
        total_mineral=Sum('toneladas_mineral'),
        dias_trabajados=Count('fecha', distinct=True)
    ).order_by('-total_mineral')[:10]

    # Calcular TN/día
    for cuad in rendimiento_cuadrillas:
        if cuad['dias_trabajados'] > 0:
            cuad['tn_por_dia'] = cuad['total_mineral'] / cuad['dias_trabajados']
        else:
            cuad['tn_por_dia'] = 0

    # Producción diaria últimos 30 días (para gráfico de línea)
    produccion_diaria = OperacionDiaria.objects.filter(
        fecha__gte=hace_30_dias, fecha__lte=hoy
    ).values('fecha').annotate(
        mineral=Sum('toneladas_mineral'),
        desmonte=Sum('toneladas_desmonte')
    ).order_by('fecha')

    # Ratio mineral/desmonte
    ratio_mensual = OperacionDiaria.objects.filter(
        fecha__gte=hace_30_dias, fecha__lte=hoy
    ).aggregate(
        total_mineral=Sum('toneladas_mineral'),
        total_desmonte=Sum('toneladas_desmonte')
    )

    ratio = None
    if ratio_mensual['total_desmonte'] and ratio_mensual['total_desmonte'] > 0:
        ratio = ratio_mensual['total_mineral'] / ratio_mensual['total_desmonte']

    # Leyes minerales promedio (últimos 30 días)
    leyes_promedio = OperacionDiaria.objects.filter(
        fecha__gte=hace_30_dias,
        ley_oro_gpt__isnull=False
    ).aggregate(
        oro=Avg('ley_oro_gpt'),
        plata=Avg('ley_plata_gpt'),
        cobre=Avg('ley_cobre_porcentaje'),
        plomo=Avg('ley_plomo_porcentaje'),
        zinc=Avg('ley_zinc_porcentaje')
    )

    context = {
        'hoy': hoy,
        # KPIs
        'produccion_hoy': produccion_hoy,
        'produccion_semanal': produccion_semanal,
        'produccion_mensual': produccion_mensual,
        'operaciones_hoy': operaciones_hoy,
        'operaciones_semana': operaciones_semana,
        'cuadrillas_activas': cuadrillas_activas,
        'cuadrillas_inactivas': cuadrillas_inactivas,
        'frentes_activos': frentes_activos,
        'frentes_por_labor': frentes_por_labor,
        'vetas_activas': vetas_activas,
        'ratio_mensual': ratio,
        'leyes_promedio': leyes_promedio,
        # Datos para gráficos
        'produccion_por_veta': produccion_por_veta,
        'avance_por_frente': avance_por_frente,
        'rendimiento_cuadrillas': rendimiento_cuadrillas,
        'produccion_diaria': produccion_diaria,
    }

    return render(request, 'operacion_minera/dashboard.html', context)


@staff_member_required
def dashboard_cuadrillas(request):
    """
    Dashboard específico de cuadrillas
    """
    cuadrillas = Cuadrilla.objects.filter(activa=True).prefetch_related(
        'historial_integrantes', 'historial_turnos'
    )

    cuadrillas_data = []
    for cuadrilla in cuadrillas:
        composicion = cuadrilla.composicion_actual
        cuadrillas_data.append({
            'cuadrilla': cuadrilla,
            'composicion': composicion,
            'dias_en_turno': cuadrilla.dias_en_turno_actual,
            'frente_actual': cuadrilla.frente_actual,
        })

    context = {
        'cuadrillas_data': cuadrillas_data,
    }

    return render(request, 'operacion_minera/dashboard_cuadrillas.html', context)


@staff_member_required
def dashboard_frentes(request):
    """
    Dashboard específico de frentes
    """
    frentes = FrenteTrabajo.objects.filter(estado='ACTIVO').select_related(
        'labor', 'veta', 'frente_padre'
    ).prefetch_related('supervisores')

    frentes_data = []
    for frente in frentes:
        supervisor_actual = frente.supervisores.filter(fecha_fin__isnull=True).first()

        frentes_data.append({
            'frente': frente,
            'supervisor': supervisor_actual,
            'tiene_supervisor': supervisor_actual is not None,
        })

    context = {
        'frentes_data': frentes_data,
    }

    return render(request, 'operacion_minera/dashboard_frentes.html', context)


@staff_member_required
def dashboard_vetas(request):
    """
    Dashboard específico de vetas
    """
    hoy = timezone.now().date()
    hace_30_dias = hoy - timedelta(days=30)

    vetas = Veta.objects.filter(estado__in=['EN_EXPLORACION', 'ACTIVO'])

    vetas_data = []
    for veta in vetas:
        # Producción últimos 30 días
        produccion = OperacionDiaria.objects.filter(
            veta=veta,
            fecha__gte=hace_30_dias
        ).aggregate(
            total_mineral=Sum('toneladas_mineral'),
            leyes_oro=Avg('ley_oro_gpt'),
            leyes_plata=Avg('ley_plata_gpt')
        )

        vetas_data.append({
            'veta': veta,
            'frentes_activos': veta.frentes.filter(estado='ACTIVO').count(),
            'produccion_30d': produccion['total_mineral'] or 0,
            'ley_oro_prom': produccion['leyes_oro'],
            'ley_plata_prom': produccion['leyes_plata'],
        })

    context = {
        'vetas_data': vetas_data,
    }

    return render(request, 'operacion_minera/dashboard_vetas.html', context)


# ==========================================
# FASE 6: TIMELINE Y CALENDARIO
# ==========================================

@staff_member_required
def timeline_cuadrillas(request):
    """
    Vista de timeline/calendario de cuadrillas con FullCalendar.js
    Permite visualizar asignaciones de cuadrillas a frentes en formato mensual
    """
    cuadrillas = Cuadrilla.objects.filter(activa=True).order_by('codigo')
    frentes = FrenteTrabajo.objects.filter(estado='ACTIVO').order_by('codigo')

    context = {
        'cuadrillas': cuadrillas,
        'frentes': frentes,
    }

    return render(request, 'operacion_minera/timeline_cuadrillas.html', context)


@staff_member_required
def calendario_operaciones(request):
    """
    Vista de calendario de operaciones diarias
    Muestra todas las operaciones registradas en formato calendario
    """
    context = {}
    return render(request, 'operacion_minera/calendario_operaciones.html', context)


@staff_member_required
def api_eventos_cuadrillas(request):
    """
    API endpoint que devuelve eventos de cuadrillas en formato FullCalendar
    Formato: [
        {
            title: 'Cuadrilla 1 → Frente A',
            start: '2025-10-01',
            end: '2025-10-15',
            backgroundColor: '#28a745',
            extendedProps: {
                cuadrilla_id: 1,
                frente_id: 5,
                cuadrilla_codigo: 'C-001',
                frente_codigo: 'FT-A'
            }
        }
    ]
    """
    # Obtener parámetros de fecha del request (FullCalendar los envía automáticamente)
    start_str = request.GET.get('start')
    end_str = request.GET.get('end')

    try:
        start = datetime.fromisoformat(start_str.replace('Z', '+00:00')).date() if start_str else timezone.now().date() - timedelta(days=30)
        end = datetime.fromisoformat(end_str.replace('Z', '+00:00')).date() if end_str else timezone.now().date() + timedelta(days=30)
    except (ValueError, AttributeError):
        start = timezone.now().date() - timedelta(days=30)
        end = timezone.now().date() + timedelta(days=30)

    # Obtener operaciones en el rango de fechas
    operaciones = OperacionDiaria.objects.filter(
        fecha__gte=start,
        fecha__lte=end
    ).select_related('cuadrilla', 'frente_trabajo').order_by('fecha')

    # Agrupar por cuadrilla-frente para crear eventos continuos
    eventos_dict = {}

    for op in operaciones:
        key = f"{op.cuadrilla.id}_{op.frente_trabajo.id}"

        if key not in eventos_dict:
            eventos_dict[key] = {
                'cuadrilla': op.cuadrilla,
                'frente': op.frente_trabajo,
                'fecha_inicio': op.fecha,
                'fecha_fin': op.fecha,
            }
        else:
            # Extender el rango si la fecha es consecutiva o cercana
            if (op.fecha - eventos_dict[key]['fecha_fin']).days <= 2:
                eventos_dict[key]['fecha_fin'] = op.fecha
            else:
                # Si hay un gap grande, crear un nuevo evento
                eventos_dict[f"{key}_{op.fecha}"] = {
                    'cuadrilla': op.cuadrilla,
                    'frente': op.frente_trabajo,
                    'fecha_inicio': op.fecha,
                    'fecha_fin': op.fecha,
                }

    # Convertir a formato FullCalendar
    eventos = []
    colores = [
        '#417690', '#28a745', '#ffc107', '#dc3545', '#6f42c1',
        '#fd7e14', '#20c997', '#e83e8c', '#17a2b8', '#6c757d'
    ]

    for idx, (key, data) in enumerate(eventos_dict.items()):
        color = colores[idx % len(colores)]

        eventos.append({
            'title': f"{data['cuadrilla'].codigo} → {data['frente'].codigo}",
            'start': data['fecha_inicio'].isoformat(),
            'end': (data['fecha_fin'] + timedelta(days=1)).isoformat(),  # FullCalendar usa end exclusivo
            'backgroundColor': color,
            'borderColor': color,
            'extendedProps': {
                'cuadrilla_id': data['cuadrilla'].id,
                'cuadrilla_codigo': data['cuadrilla'].codigo,
                'cuadrilla_nombre': data['cuadrilla'].nombre,
                'frente_id': data['frente'].id,
                'frente_codigo': data['frente'].codigo,
                'frente_nombre': data['frente'].nombre,
            }
        })

    return JsonResponse(eventos, safe=False)


@staff_member_required
def api_eventos_operaciones(request):
    """
    API endpoint que devuelve operaciones diarias en formato FullCalendar
    Cada operación aparece como un punto en el calendario
    """
    start_str = request.GET.get('start')
    end_str = request.GET.get('end')

    try:
        start = datetime.fromisoformat(start_str.replace('Z', '+00:00')).date() if start_str else timezone.now().date() - timedelta(days=30)
        end = datetime.fromisoformat(end_str.replace('Z', '+00:00')).date() if end_str else timezone.now().date() + timedelta(days=30)
    except (ValueError, AttributeError):
        start = timezone.now().date() - timedelta(days=30)
        end = timezone.now().date() + timedelta(days=30)

    operaciones = OperacionDiaria.objects.filter(
        fecha__gte=start,
        fecha__lte=end
    ).select_related('cuadrilla', 'frente_trabajo', 'veta')

    eventos = []

    for op in operaciones:
        # Color según si hubo incidentes
        color = '#dc3545' if op.hubo_incidentes else '#28a745'

        # Título con información clave
        veta_info = op.veta.codigo if op.veta else 'CRUCERO'
        title = f"{op.cuadrilla.codigo} | {op.frente_trabajo.codigo} | {veta_info} | {op.toneladas_mineral:.1f} TN"

        eventos.append({
            'title': title,
            'start': op.fecha.isoformat(),
            'allDay': True,
            'backgroundColor': color,
            'borderColor': color,
            'extendedProps': {
                'operacion_id': op.id,
                'cuadrilla': op.cuadrilla.codigo,
                'frente': op.frente_trabajo.codigo,
                'veta': veta_info,
                'mineral': float(op.toneladas_mineral),
                'desmonte': float(op.toneladas_desmonte),
                'avance': float(op.avance_metros_lineales),
                'hubo_incidentes': op.hubo_incidentes,
                'turno': op.turno,
            }
        })

    return JsonResponse(eventos, safe=False)


# ==========================================
# FASE 7: ÁRBOL JERÁRQUICO DE FRENTES
# ==========================================

@staff_member_required
def arbol_frentes(request):
    """
    Vista de árbol jerárquico: Labor → Frentes → Sub-frentes
    Usando JSTree para visualización interactiva
    """
    labores = Labor.objects.prefetch_related('frentes').order_by('nombre')

    context = {
        'labores': labores,
    }

    return render(request, 'operacion_minera/arbol_frentes.html', context)


@staff_member_required
def api_arbol_frentes(request):
    """
    API endpoint que devuelve la estructura jerárquica en formato JSTree
    Formato: [
        {
            id: 'labor_1',
            text: 'Labor Principal',
            children: [
                {
                    id: 'frente_5',
                    text: 'Frente A (ACTIVO)',
                    icon: 'icon-class',
                    state: { opened: true },
                    children: [...]
                }
            ]
        }
    ]
    """
    labores = Labor.objects.prefetch_related(
        'frentes__frente_padre',
        'frentes__sub_frentes'
    ).order_by('nombre')

    def construir_nodo_frente(frente, nivel=0):
        """Construye recursivamente un nodo de frente con sus sub-frentes"""
        # Iconos según tipo de frente
        iconos = {
            'GALERIA': 'fas fa-arrows-alt-h',
            'CHIMENEA': 'fas fa-arrows-alt-v',
            'CRUCERO': 'fas fa-times',
            'RAMPA': 'fas fa-level-up-alt',
            'PIQUE': 'fas fa-arrow-down',
            'TAJO': 'fas fa-cube',
        }

        # Color según estado
        colores_estado = {
            'ACTIVO': '#28a745',
            'INACTIVO': '#6c757d',
            'EN_DESARROLLO': '#ffc107',
            'AGOTADO': '#dc3545',
        }

        icon = iconos.get(frente.tipo_frente, 'fas fa-map-marker')
        color = colores_estado.get(frente.estado, '#6c757d')

        # Información adicional para el tooltip
        info_adicional = []
        if frente.veta:
            info_adicional.append(f"Veta: {frente.veta.codigo}")
        if frente.nivel_mina:
            info_adicional.append(f"Nivel: {frente.nivel_mina}")

        texto = f"{frente.codigo} - {frente.nombre} ({frente.get_estado_display()})"
        if info_adicional:
            texto += f" [{', '.join(info_adicional)}]"

        nodo = {
            'id': f'frente_{frente.id}',
            'text': texto,
            'icon': icon,
            'state': {
                'opened': nivel < 2,  # Auto-abrir primeros 2 niveles
            },
            'li_attr': {
                'style': f'color: {color};'
            },
            'a_attr': {
                'href': f'/admin/operacion_minera/frentetrabajo/{frente.id}/change/',
                'title': f"{frente.get_tipo_frente_display()} | Estado: {frente.get_estado_display()}"
            },
            'data': {
                'frente_id': frente.id,
                'tipo': frente.tipo_frente,
                'estado': frente.estado,
                'veta_id': frente.veta.id if frente.veta else None,
            }
        }

        # Recursivamente agregar sub-frentes
        sub_frentes = frente.sub_frentes.all().order_by('codigo')
        if sub_frentes.exists():
            nodo['children'] = [construir_nodo_frente(sf, nivel + 1) for sf in sub_frentes]

        return nodo

    # Construir árbol completo
    arbol = []

    for labor in labores:
        # Obtener solo frentes principales (sin padre)
        frentes_principales = labor.frentes.filter(frente_padre__isnull=True).order_by('codigo')

        if frentes_principales.exists():
            nodo_labor = {
                'id': f'labor_{labor.id}',
                'text': f"{labor.nombre} ({frentes_principales.count()} frentes)",
                'icon': 'fas fa-industry',
                'state': {
                    'opened': True,
                },
                'li_attr': {
                    'style': 'font-weight: bold; color: #417690;'
                },
                'a_attr': {
                    'href': f'/admin/operacion_minera/labor/{labor.id}/change/',
                },
                'children': [construir_nodo_frente(frente) for frente in frentes_principales]
            }

            arbol.append(nodo_labor)

    return JsonResponse(arbol, safe=False)


# ==========================================
# FASE 9: CENTRO DE NOTIFICACIONES
# ==========================================

@staff_member_required
def centro_notificaciones(request):
    """
    Centro de notificaciones con todas las alertas del sistema.
    Muestra alertas pendientes, en revisión y permite gestionarlas.
    """
    from apps.operacion_minera.models import Alerta
    from apps.operacion_minera.choices import EstadoAlerta, PrioridadAlerta

    # Filtros desde request
    filtro_estado = request.GET.get('estado', 'activas')  # activas, todas, resueltas
    filtro_prioridad = request.GET.get('prioridad', '')

    # Query base
    alertas_qs = Alerta.objects.select_related(
        'cuadrilla',
        'frente_trabajo',
        'operacion',
        'visto_por',
        'resuelto_por'
    )

    # Aplicar filtros
    if filtro_estado == 'activas':
        alertas_qs = alertas_qs.filter(
            estado__in=[EstadoAlerta.PENDIENTE, EstadoAlerta.EN_REVISION]
        )
    elif filtro_estado == 'resueltas':
        alertas_qs = alertas_qs.filter(estado=EstadoAlerta.RESUELTA)
    # 'todas' no filtra

    if filtro_prioridad:
        alertas_qs = alertas_qs.filter(prioridad=filtro_prioridad)

    # Ordenar por prioridad y fecha
    alertas = alertas_qs.order_by('-prioridad', '-fecha_generacion')

    # Estadísticas
    total_pendientes = Alerta.objects.filter(estado=EstadoAlerta.PENDIENTE).count()
    total_en_revision = Alerta.objects.filter(estado=EstadoAlerta.EN_REVISION).count()
    total_criticas = Alerta.objects.filter(
        prioridad=PrioridadAlerta.CRITICA,
        estado__in=[EstadoAlerta.PENDIENTE, EstadoAlerta.EN_REVISION]
    ).count()
    total_altas = Alerta.objects.filter(
        prioridad=PrioridadAlerta.ALTA,
        estado__in=[EstadoAlerta.PENDIENTE, EstadoAlerta.EN_REVISION]
    ).count()

    context = {
        'alertas': alertas[:100],  # Limitar a 100 para performance
        'filtro_estado': filtro_estado,
        'filtro_prioridad': filtro_prioridad,
        'stats': {
            'pendientes': total_pendientes,
            'en_revision': total_en_revision,
            'criticas': total_criticas,
            'altas': total_altas,
        }
    }

    return render(request, 'operacion_minera/centro_notificaciones.html', context)
