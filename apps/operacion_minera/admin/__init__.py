"""
Admins del módulo Operación Minera
"""
from .labor import LaborAdmin
from .veta import VetaAdmin
from .frente import (
    FrenteTrabajoAdmin,
    SupervisorFrenteTrabajoAdmin,
    CruceVetaAdmin,
    SupervisorFrenteTrabajoInline,
    CruceVetaInline,
)
from .configuracion import ConfiguracionSupervisoresAdmin
from .cuadrilla import (
    CuadrillaAdmin,
    HistorialIntegrantesCuadrillaAdmin,
    HistorialTurnoCuadrillaAdmin,
    CalendarioCuadrillaAdmin,
    HistorialIntegrantesCuadrillaInline,
    HistorialTurnoCuadrillaInline,
)
from .operacion import OperacionDiariaAdmin
from .alerta import AlertaAdmin  # FASE 9

__all__ = [
    'LaborAdmin',
    'VetaAdmin',
    'FrenteTrabajoAdmin',
    'SupervisorFrenteTrabajoAdmin',
    'CruceVetaAdmin',
    'SupervisorFrenteTrabajoInline',
    'CruceVetaInline',
    'ConfiguracionSupervisoresAdmin',
    'CuadrillaAdmin',
    'HistorialIntegrantesCuadrillaAdmin',
    'HistorialTurnoCuadrillaAdmin',
    'CalendarioCuadrillaAdmin',
    'HistorialIntegrantesCuadrillaInline',
    'HistorialTurnoCuadrillaInline',
    'OperacionDiariaAdmin',
    'AlertaAdmin',  # FASE 9
]


# Registrar todos los modelos en el custom admin site
from apps.autenticacion.admin_site import minerp_admin_site
from apps.operacion_minera.models import (
    Labor,
    Veta,
    FrenteTrabajo,
    SupervisorFrenteTrabajo,
    CruceVeta,
    ConfiguracionSupervisores,
    Cuadrilla,
    HistorialIntegrantesCuadrilla,
    HistorialTurnoCuadrilla,
    CalendarioCuadrilla,
    OperacionDiaria,
    Alerta,
)

minerp_admin_site.register(Labor, LaborAdmin)
minerp_admin_site.register(Veta, VetaAdmin)
minerp_admin_site.register(FrenteTrabajo, FrenteTrabajoAdmin)
minerp_admin_site.register(SupervisorFrenteTrabajo, SupervisorFrenteTrabajoAdmin)
minerp_admin_site.register(CruceVeta, CruceVetaAdmin)
minerp_admin_site.register(ConfiguracionSupervisores, ConfiguracionSupervisoresAdmin)
minerp_admin_site.register(Cuadrilla, CuadrillaAdmin)
minerp_admin_site.register(HistorialIntegrantesCuadrilla, HistorialIntegrantesCuadrillaAdmin)
minerp_admin_site.register(HistorialTurnoCuadrilla, HistorialTurnoCuadrillaAdmin)
minerp_admin_site.register(CalendarioCuadrilla, CalendarioCuadrillaAdmin)
minerp_admin_site.register(OperacionDiaria, OperacionDiariaAdmin)
minerp_admin_site.register(Alerta, AlertaAdmin)
