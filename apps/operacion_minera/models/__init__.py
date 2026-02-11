"""
Modelos del módulo Operación Minera
"""
from .labor import Labor
from .veta import Veta
from .frente import FrenteTrabajo, SupervisorFrenteTrabajo, CruceVeta
from .configuracion import ConfiguracionSupervisores
from .cuadrilla import (
    Cuadrilla,
    HistorialIntegrantesCuadrilla,
    HistorialTurnoCuadrilla,
    CalendarioCuadrilla,
)
from .operacion import OperacionDiaria
from .alerta import Alerta  # FASE 9

__all__ = [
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
    'Alerta',  # FASE 9
]
