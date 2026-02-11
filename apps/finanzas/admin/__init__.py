"""
Admins del módulo Finanzas
"""
# Imports from individual admin files
from .socio import SocioAdmin, ParticipacionRegistralInline, ParticipacionNoRegistralInline, MultaSocioInline
from .participacion import ParticipacionRegistralAdmin, ParticipacionNoRegistralAdmin
from .equipo import EquipoAdmin
from .cuenta import CuentaFinancieraAdmin, DetalleVentaAdmin
from .cuota import CuotaAdmin, PagoSocioInline
from .egreso import EgresoAdmin, TipoEgresoAdmin, ProveedorAdmin, ProductoEgresoInline
from .producto import ProductoTipicoAdmin, ProductoEgresoAdmin
from .configuracion import ConfiguracionEmpresaAdmin

__all__ = [
    # Admins principales
    'SocioAdmin',
    'ParticipacionRegistralAdmin',
    'ParticipacionNoRegistralAdmin',
    'EquipoAdmin',
    'CuentaFinancieraAdmin',
    'DetalleVentaAdmin',
    'CuotaAdmin',
    'EgresoAdmin',
    'TipoEgresoAdmin',
    'ProveedorAdmin',
    'ProductoTipicoAdmin',
    'ProductoEgresoAdmin',
    'ConfiguracionEmpresaAdmin',
    # Inlines
    'ParticipacionRegistralInline',
    'ParticipacionNoRegistralInline',
    'MultaSocioInline',
    'PagoSocioInline',
    'ProductoEgresoInline',
]

# Registrar todos los modelos en el custom admin site
from apps.autenticacion.admin_site import minerp_admin_site
from apps.finanzas.models import (
    Socio,
    ParticipacionRegistral,
    ParticipacionNoRegistral,
    Equipo,
    CuentaFinanciera,
    DetalleVenta,
    Egreso,
    TipoEgreso,
    Proveedor,
    ProductoTipico,
    ProductoEgreso,
    Cuota,
    ConfiguracionEmpresa,
)

# Registrar todos los admins
minerp_admin_site.register(Socio, SocioAdmin)
minerp_admin_site.register(ParticipacionRegistral, ParticipacionRegistralAdmin)
minerp_admin_site.register(ParticipacionNoRegistral, ParticipacionNoRegistralAdmin)
minerp_admin_site.register(Equipo, EquipoAdmin)
minerp_admin_site.register(CuentaFinanciera, CuentaFinancieraAdmin)
minerp_admin_site.register(DetalleVenta, DetalleVentaAdmin)
minerp_admin_site.register(Cuota, CuotaAdmin)
minerp_admin_site.register(Egreso, EgresoAdmin)
minerp_admin_site.register(TipoEgreso, TipoEgresoAdmin)
minerp_admin_site.register(Proveedor, ProveedorAdmin)
minerp_admin_site.register(ProductoTipico, ProductoTipicoAdmin)
minerp_admin_site.register(ProductoEgreso, ProductoEgresoAdmin)
minerp_admin_site.register(ConfiguracionEmpresa, ConfiguracionEmpresaAdmin)
