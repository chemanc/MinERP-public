"""
Admins del módulo Core (Multi-Tenant)

Estos admins SOLO son accesibles para superusuarios.
"""
from .empresa import EmpresaAdmin
from .acceso_empresa import AccesoEmpresaAdmin

__all__ = ['EmpresaAdmin', 'AccesoEmpresaAdmin']
