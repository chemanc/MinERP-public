"""
Catálogo de modelos por módulo del sistema MinERP
"""

from django.db import models


class ModuloSistema(models.TextChoices):
    """Módulos disponibles en el sistema MinERP"""
    PERSONAL = 'personal', 'Personal'
    FINANZAS = 'finanzas', 'Finanzas'
    MONETARIO = 'monetario', 'Monetario'
    OPERACION_MINERA = 'operacion_minera', 'Operación Minera'
    ALMACEN = 'almacen', 'Almacén'
    INVENTARIO = 'inventario', 'Inventario'


MODELOS_POR_MODULO = {
    'personal': [
        'Trabajador',
        'Cargo',
        'HistorialSueldo',
        'RegimenLaboral',
        'PeriodoPagado',
        'Pago',
        'RegistroTrabajo',
        'EventoLaboral',
        'CuentaBancaria',
    ],
    'finanzas': [
        'Socio',
        'ParticipacionRegistral',
        'ParticipacionNoRegistral',
        'Equipo',
        'CuentaFinanciera',
        'TipoIngreso',
        'Ingreso',
        'DetalleVenta',
        'TipoEgreso',
        'Egreso',
        'Proveedor',
        'ProductoTipico',
        'ProductoEgreso',
        'Cuota',
        'PagoSocio',
        'MultaSocio',
    ],
    'monetario': [
        'Moneda',
        'TipoCambio',
        'MonedaConfiguracion',
        'CasaCambio',
        'TransaccionCambio',
    ],
    'operacion_minera': [
        'Labor',
        'Veta',
        'FrenteTrabajo',
        'SupervisorFrenteTrabajo',
        'CruceVeta',
        'ConfiguracionSupervisores',
        'Cuadrilla',
        'HistorialIntegrantesCuadrilla',
        'HistorialTurnoCuadrilla',
        'CalendarioCuadrilla',
        'OperacionDiaria',
    ],
}
