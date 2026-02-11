"""
Integración entre Operación Minera y otros módulos (Personal, Finanzas)

FASE 8: Este módulo proporciona utilidades para:
1. Conectar Trabajador (Personal) con IntegranteCuadrilla (Operación Minera)
2. Calcular valor económico de producción usando datos de Finanzas
3. Obtener estadísticas cruzadas entre módulos
"""
from decimal import Decimal
from django.db.models import Sum, Q, Count
from django.utils import timezone
from datetime import timedelta


def obtener_cuadrilla_actual_trabajador(trabajador):
    """
    Obtiene la cuadrilla actual de un trabajador desde Personal.

    Args:
        trabajador: Instancia de apps.personal.models.Trabajador

    Returns:
        IntegranteCuadrilla o None si no está asignado
    """
    from apps.operacion_minera.models import IntegranteCuadrilla

    return IntegranteCuadrilla.objects.filter(
        trabajador=trabajador,
        fecha_salida__isnull=True
    ).select_related('cuadrilla').first()


def obtener_produccion_trabajador(trabajador, fecha_inicio=None, fecha_fin=None):
    """
    Obtiene la producción total de un trabajador a través de sus cuadrillas.

    Args:
        trabajador: Instancia de apps.personal.models.Trabajador
        fecha_inicio: Fecha inicial del período (None = últimos 30 días)
        fecha_fin: Fecha final del período (None = hoy)

    Returns:
        dict con estadísticas de producción
    """
    from apps.operacion_minera.models import OperacionDiaria, IntegranteCuadrilla

    if fecha_fin is None:
        fecha_fin = timezone.now().date()
    if fecha_inicio is None:
        fecha_inicio = fecha_fin - timedelta(days=30)

    # Obtener todas las cuadrillas en las que ha participado
    cuadrillas_ids = IntegranteCuadrilla.objects.filter(
        trabajador=trabajador
    ).values_list('cuadrilla_id', flat=True)

    # Obtener operaciones de esas cuadrillas en el período
    produccion = OperacionDiaria.objects.filter(
        cuadrilla_id__in=cuadrillas_ids,
        fecha__gte=fecha_inicio,
        fecha__lte=fecha_fin
    ).aggregate(
        total_mineral=Sum('toneladas_mineral'),
        total_desmonte=Sum('toneladas_desmonte'),
        total_avance=Sum('avance_metros_lineales'),
        dias_trabajados=Count('id', distinct=True)
    )

    # Calcular promedios
    dias = produccion['dias_trabajados'] or 1

    return {
        'total_mineral': produccion['total_mineral'] or Decimal('0'),
        'total_desmonte': produccion['total_desmonte'] or Decimal('0'),
        'total_avance': produccion['total_avance'] or Decimal('0'),
        'dias_trabajados': dias,
        'promedio_mineral_dia': (produccion['total_mineral'] or Decimal('0')) / dias,
        'promedio_avance_dia': (produccion['total_avance'] or Decimal('0')) / dias,
    }


def calcular_valor_produccion_operacion(operacion, precio_oro_onza=None, precio_plata_onza=None):
    """
    Calcula el valor económico estimado de una operación minera.

    Utiliza las leyes minerales y precios de mercado para estimar el valor.

    Args:
        operacion: Instancia de OperacionDiaria
        precio_oro_onza: Precio del oro por onza troy (USD). Si None, usa valor por defecto
        precio_plata_onza: Precio de la plata por onza troy (USD). Si None, usa valor por defecto

    Returns:
        dict con valores calculados en USD y PEN
    """
    from apps.monetario.models import TipoCambio

    # Precios por defecto (actualizables manualmente)
    if precio_oro_onza is None:
        precio_oro_onza = Decimal('2000.00')  # USD por onza troy
    if precio_plata_onza is None:
        precio_plata_onza = Decimal('24.00')  # USD por onza troy

    # Constantes de conversión
    GRAMOS_POR_ONZA_TROY = Decimal('31.1035')
    TONELADAS_A_GRAMOS = Decimal('1000000')

    # Cálculo de contenido metálico
    toneladas_mineral = operacion.toneladas_mineral

    # Oro: ley en g/t → gramos totales → onzas troy
    if operacion.ley_oro_gpt:
        gramos_oro = toneladas_mineral * operacion.ley_oro_gpt
        onzas_oro = gramos_oro / GRAMOS_POR_ONZA_TROY
        valor_oro_usd = onzas_oro * precio_oro_onza
    else:
        gramos_oro = onzas_oro = valor_oro_usd = Decimal('0')

    # Plata: ley en g/t → gramos totales → onzas troy
    if operacion.ley_plata_gpt:
        gramos_plata = toneladas_mineral * operacion.ley_plata_gpt
        onzas_plata = gramos_plata / GRAMOS_POR_ONZA_TROY
        valor_plata_usd = onzas_plata * precio_plata_onza
    else:
        gramos_plata = onzas_plata = valor_plata_usd = Decimal('0')

    # Otros metales (simplificado, solo contenido metálico)
    # Nota: Para cobre, plomo, zinc se necesitarían precios de mercado adicionales
    valor_otros_metales_usd = Decimal('0')

    # Total en USD
    valor_total_usd = valor_oro_usd + valor_plata_usd + valor_otros_metales_usd

    # Convertir a PEN usando tipo de cambio actual
    try:
        # Obtener tipo de cambio más reciente
        tipo_cambio = TipoCambio.objects.filter(
            moneda_origen__codigo='USD',
            moneda_destino__codigo='PEN'
        ).order_by('-fecha').first()

        if tipo_cambio:
            tasa = tipo_cambio.tasa_compra
        else:
            tasa = Decimal('3.75')  # Tasa por defecto si no hay datos
    except:
        tasa = Decimal('3.75')  # Tasa por defecto en caso de error

    valor_total_pen = valor_total_usd * tasa

    return {
        'oro': {
            'gramos': float(gramos_oro),
            'onzas_troy': float(onzas_oro),
            'valor_usd': float(valor_oro_usd),
            'precio_onza_usd': float(precio_oro_onza),
        },
        'plata': {
            'gramos': float(gramos_plata),
            'onzas_troy': float(onzas_plata),
            'valor_usd': float(valor_plata_usd),
            'precio_onza_usd': float(precio_plata_onza),
        },
        'resumen': {
            'valor_total_usd': float(valor_total_usd),
            'valor_total_pen': float(valor_total_pen),
            'tipo_cambio_usd_pen': float(tasa),
        }
    }


def obtener_estadisticas_cuadrilla_completas(cuadrilla, fecha_inicio=None, fecha_fin=None):
    """
    Obtiene estadísticas completas de una cuadrilla incluyendo:
    - Composición actual con datos de Personal
    - Producción acumulada
    - Valor económico generado
    - Eficiencia del equipo

    Args:
        cuadrilla: Instancia de Cuadrilla
        fecha_inicio: Fecha inicial del período
        fecha_fin: Fecha final del período

    Returns:
        dict con estadísticas completas
    """
    from apps.operacion_minera.models import OperacionDiaria

    if fecha_fin is None:
        fecha_fin = timezone.now().date()
    if fecha_inicio is None:
        fecha_inicio = fecha_fin - timedelta(days=30)

    # Composición actual
    composicion = cuadrilla.composicion_actual

    # Datos de integrantes desde Personal
    integrantes_info = []
    for rol, integrante in composicion.items():
        if integrante and hasattr(integrante, 'trabajador'):
            trabajador = integrante.trabajador
            integrantes_info.append({
                'rol': rol,
                'nombre_completo': f"{trabajador.apellidos}, {trabajador.nombres}",
                'dni': trabajador.dni,
                'cargo': trabajador.cargo_actual.nombre if trabajador.cargo_actual else None,
                'fecha_ingreso': integrante.fecha_ingreso.isoformat(),
            })

    # Producción del período
    operaciones = OperacionDiaria.objects.filter(
        cuadrilla=cuadrilla,
        fecha__gte=fecha_inicio,
        fecha__lte=fecha_fin
    )

    produccion = operaciones.aggregate(
        total_mineral=Sum('toneladas_mineral'),
        total_desmonte=Sum('toneladas_desmonte'),
        total_avance=Sum('avance_metros_lineales'),
        operaciones_count=Count('id')
    )

    # Calcular valor económico total
    valor_total_usd = Decimal('0')
    valor_total_pen = Decimal('0')

    for operacion in operaciones:
        if operacion.ley_oro_gpt or operacion.ley_plata_gpt:
            valor = calcular_valor_produccion_operacion(operacion)
            valor_total_usd += Decimal(str(valor['resumen']['valor_total_usd']))
            valor_total_pen += Decimal(str(valor['resumen']['valor_total_pen']))

    # Eficiencia (valor por día trabajado)
    dias_trabajados = produccion['operaciones_count'] or 1
    eficiencia_usd_dia = valor_total_usd / dias_trabajados
    eficiencia_pen_dia = valor_total_pen / dias_trabajados

    return {
        'cuadrilla': {
            'codigo': cuadrilla.codigo,
            'nombre': cuadrilla.nombre,
            'turno_actual': cuadrilla.turno_actual,
            'activa': cuadrilla.activa,
        },
        'composicion': {
            'completa': cuadrilla.composicion_completa,
            'integrantes': integrantes_info,
        },
        'produccion': {
            'total_mineral': float(produccion['total_mineral'] or 0),
            'total_desmonte': float(produccion['total_desmonte'] or 0),
            'total_avance': float(produccion['total_avance'] or 0),
            'dias_trabajados': dias_trabajados,
            'promedio_mineral_dia': float((produccion['total_mineral'] or 0) / dias_trabajados),
            'promedio_avance_dia': float((produccion['total_avance'] or 0) / dias_trabajados),
        },
        'valor_economico': {
            'total_usd': float(valor_total_usd),
            'total_pen': float(valor_total_pen),
            'promedio_usd_dia': float(eficiencia_usd_dia),
            'promedio_pen_dia': float(eficiencia_pen_dia),
        }
    }


def sincronizar_trabajador_con_cuadrilla(trabajador, cuadrilla, rol, fecha_ingreso=None):
    """
    Asigna un trabajador a una cuadrilla verificando su disponibilidad.

    Args:
        trabajador: Instancia de apps.personal.models.Trabajador
        cuadrilla: Instancia de Cuadrilla
        rol: TipoIntegranteCuadrilla (PERFORISTA, AYUDANTE, PEON)
        fecha_ingreso: Fecha de ingreso a la cuadrilla (None = hoy)

    Returns:
        IntegranteCuadrilla creado

    Raises:
        ValidationError si el trabajador no está disponible
    """
    from apps.operacion_minera.models import IntegranteCuadrilla
    from django.core.exceptions import ValidationError

    if fecha_ingreso is None:
        fecha_ingreso = timezone.now().date()

    # Verificar que el trabajador esté activo
    if trabajador.estado_laboral != 'ACTIVO':
        raise ValidationError(
            f"El trabajador {trabajador.nombres} {trabajador.apellidos} "
            f"no está en estado ACTIVO (estado actual: {trabajador.estado_laboral})"
        )

    # Verificar que no esté en otra cuadrilla
    cuadrilla_actual = obtener_cuadrilla_actual_trabajador(trabajador)
    if cuadrilla_actual:
        raise ValidationError(
            f"El trabajador ya está asignado a la cuadrilla {cuadrilla_actual.cuadrilla.codigo}"
        )

    # Crear integrante
    integrante = IntegranteCuadrilla.objects.create(
        cuadrilla=cuadrilla,
        trabajador=trabajador,
        tipo_integrante=rol,
        fecha_ingreso=fecha_ingreso
    )

    return integrante
