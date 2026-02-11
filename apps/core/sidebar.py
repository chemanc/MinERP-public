"""
Sidebar dinámico para MinERP
Filtra módulos según tipo de usuario y empresa activa
"""
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _


def get_sidebar(request):
    """
    Retorna el sidebar dinámico según el tipo de usuario.

    - Superadmin: Ve TODO (Multi-Empresa, Autenticación, todos los módulos)
    - Usuarios regulares: Solo ven los módulos a los que tienen acceso
    """
    is_superuser = request.user.is_superuser

    navigation = [
        # ===== INICIO =====
        {
            "title": _("Inicio"),
            "separator": True,
            "items": [
                {
                    "title": _("Dashboard"),
                    "icon": "dashboard",
                    "link": reverse_lazy("admin:index"),
                },
            ],
        },
    ]

    # ===== MÓDULO CORE (MULTI-TENANT) - SOLO SUPERADMIN =====
    if is_superuser:
        navigation.append({
            "title": _("Multi-Empresa"),
            "separator": True,
            "collapsible": True,
            "items": [
                {
                    "title": _("Empresas"),
                    "icon": "business",
                    "link": reverse_lazy("admin:core_empresa_changelist"),
                },
                {
                    "title": _("Accesos de Usuarios"),
                    "icon": "vpn_key",
                    "link": reverse_lazy("admin:core_accesoempresa_changelist"),
                },
            ],
        })

    # ===== MÓDULO AUTENTICACIÓN - SOLO SUPERADMIN =====
    if is_superuser:
        navigation.append({
            "title": _("Autenticación y Permisos"),
            "separator": True,
            "collapsible": True,
            "items": [
                {
                    "title": _("Usuarios"),
                    "icon": "person",
                    "link": reverse_lazy("admin:auth_user_changelist"),
                },
                {
                    "title": _("Grupos"),
                    "icon": "group",
                    "link": reverse_lazy("admin:auth_group_changelist"),
                },
                {
                    "title": _("Perfiles de Usuario"),
                    "icon": "badge",
                    "link": reverse_lazy("admin:autenticacion_perfilusuario_changelist"),
                },
                {
                    "title": _("Permisos de Módulos"),
                    "icon": "lock",
                    "link": reverse_lazy("admin:autenticacion_permisomodulo_changelist"),
                },
            ],
        })

    # ===== MÓDULO PERSONAL =====
    navigation.append({
        "title": _("Personal"),
        "separator": True,
        "collapsible": True,
        "items": [
            {
                "title": _("Cargos"),
                "icon": "work",
                "link": reverse_lazy("admin:personal_cargo_changelist"),
            },
            {
                "title": _("Regímenes Laborales"),
                "icon": "schedule",
                "link": reverse_lazy("admin:personal_regimenlaboral_changelist"),
            },
            {
                "title": _("Historial de Sueldos"),
                "icon": "payments",
                "link": reverse_lazy("admin:personal_historialsueldo_changelist"),
            },
            {
                "title": _("Trabajadores"),
                "icon": "person",
                "link": reverse_lazy("admin:personal_trabajador_changelist"),
            },
            {
                "title": _("Eventos Laborales"),
                "icon": "event_note",
                "link": reverse_lazy("admin:personal_eventolaboral_changelist"),
            },
            {
                "title": _("Períodos Pagados"),
                "icon": "event",
                "link": reverse_lazy("admin:personal_periodopagado_changelist"),
            },
            {
                "title": _("Registros de Trabajo"),
                "icon": "assignment",
                "link": reverse_lazy("admin:personal_registrotrabajo_changelist"),
            },
            {
                "title": _("Pagos"),
                "icon": "account_balance_wallet",
                "link": reverse_lazy("admin:personal_pago_changelist"),
            },
            {
                "title": _("Cuentas Bancarias"),
                "icon": "account_balance",
                "link": reverse_lazy("admin:personal_cuentabancaria_changelist"),
            },
        ],
    })

    # ===== MÓDULO FINANZAS =====
    navigation.append({
        "title": _("Finanzas"),
        "separator": True,
        "collapsible": True,
        "items": [
            {
                "title": _("Socios"),
                "icon": "person_add",
                "link": reverse_lazy("admin:finanzas_socio_changelist"),
            },
            {
                "title": _("Participaciones Registrales"),
                "icon": "gavel",
                "link": reverse_lazy("admin:finanzas_participacionregistral_changelist"),
            },
            {
                "title": _("Participaciones No Registrales"),
                "icon": "handshake",
                "link": reverse_lazy("admin:finanzas_participacionnoregistral_changelist"),
            },
            {
                "title": _("Equipos"),
                "icon": "precision_manufacturing",
                "link": reverse_lazy("admin:finanzas_equipo_changelist"),
            },
            {
                "title": _("Cuentas Financieras"),
                "icon": "credit_card",
                "link": reverse_lazy("admin:finanzas_cuentafinanciera_changelist"),
            },
            {
                "title": _("Detalles de Venta"),
                "icon": "point_of_sale",
                "link": reverse_lazy("admin:finanzas_detalleventa_changelist"),
            },
            {
                "title": _("Egresos"),
                "icon": "trending_down",
                "link": reverse_lazy("admin:finanzas_egreso_changelist"),
            },
            {
                "title": _("Proveedores"),
                "icon": "store",
                "link": reverse_lazy("admin:finanzas_proveedor_changelist"),
            },
            {
                "title": _("Productos Típicos"),
                "icon": "inventory",
                "link": reverse_lazy("admin:finanzas_productotipico_changelist"),
            },
            {
                "title": _("Productos en Egresos"),
                "icon": "shopping_cart",
                "link": reverse_lazy("admin:finanzas_productoegreso_changelist"),
            },
            {
                "title": _("Cuotas"),
                "icon": "receipt",
                "link": reverse_lazy("admin:finanzas_cuota_changelist"),
            },
            {
                "title": _("Tipos de Egreso"),
                "icon": "category",
                "link": reverse_lazy("admin:finanzas_tipoegreso_changelist"),
            },
            {
                "title": _("Configuración Empresa"),
                "icon": "settings",
                "link": reverse_lazy("admin:finanzas_configuracionempresa_changelist"),
            },
        ],
    })

    # ===== MÓDULO SISTEMA MONETARIO =====
    navigation.append({
        "title": _("Sistema Monetario"),
        "separator": True,
        "collapsible": True,
        "items": [
            {
                "title": _("Monedas"),
                "icon": "paid",
                "link": reverse_lazy("admin:monetario_moneda_changelist"),
            },
            {
                "title": _("Tipos de Cambio"),
                "icon": "currency_exchange",
                "link": reverse_lazy("admin:monetario_tipocambio_changelist"),
            },
            {
                "title": _("Configuración de Monedas"),
                "icon": "tune",
                "link": reverse_lazy("admin:monetario_monedaconfiguracion_changelist"),
            },
            {
                "title": _("Casas de Cambio"),
                "icon": "store",
                "link": reverse_lazy("admin:monetario_casacambio_changelist"),
            },
            {
                "title": _("Transacciones de Cambio"),
                "icon": "swap_horiz",
                "link": reverse_lazy("admin:monetario_transaccioncambio_changelist"),
            },
        ],
    })

    # ===== MÓDULO OPERACIÓN MINERA =====
    navigation.append({
        "title": _("Operación Minera"),
        "separator": True,
        "collapsible": True,
        "items": [
            {
                "title": _("Labores"),
                "icon": "factory",
                "link": reverse_lazy("admin:operacion_minera_labor_changelist"),
            },
            {
                "title": _("Vetas"),
                "icon": "diamond",
                "link": reverse_lazy("admin:operacion_minera_veta_changelist"),
            },
            {
                "title": _("Frentes de Trabajo"),
                "icon": "route",
                "link": reverse_lazy("admin:operacion_minera_frentetrabajo_changelist"),
            },
            {
                "title": _("Cuadrillas"),
                "icon": "groups",
                "link": reverse_lazy("admin:operacion_minera_cuadrilla_changelist"),
            },
            {
                "title": _("Historial Integrantes"),
                "icon": "person_add",
                "link": reverse_lazy("admin:operacion_minera_historialintegrantescuadrilla_changelist"),
            },
            {
                "title": _("Historial Turnos"),
                "icon": "schedule",
                "link": reverse_lazy("admin:operacion_minera_historialturnocuadrilla_changelist"),
            },
            {
                "title": _("Calendario Cuadrillas"),
                "icon": "calendar_month",
                "link": reverse_lazy("admin:operacion_minera_calendariocuadrilla_changelist"),
            },
            {
                "title": _("Supervisores de Frente"),
                "icon": "supervisor_account",
                "link": reverse_lazy("admin:operacion_minera_supervisorfrentetrabajo_changelist"),
            },
            {
                "title": _("Cruces de Veta"),
                "icon": "merge",
                "link": reverse_lazy("admin:operacion_minera_cruceveta_changelist"),
            },
            {
                "title": _("Configuración Supervisores"),
                "icon": "settings",
                "link": reverse_lazy("admin:operacion_minera_configuracionsupervisores_changelist"),
            },
            {
                "title": _("Operaciones Diarias"),
                "icon": "today",
                "link": reverse_lazy("admin:operacion_minera_operaciondiaria_changelist"),
            },
            {
                "title": _("Alertas"),
                "icon": "notification_important",
                "link": reverse_lazy("admin:operacion_minera_alerta_changelist"),
            },
        ],
    })

    # ===== DASHBOARDS MINEROS =====
    navigation.append({
        "title": _("Dashboards Mineros"),
        "separator": True,
        "collapsible": True,
        "items": [
            {
                "title": _("Dashboard Principal"),
                "icon": "dashboard",
                "link": "/operacion-minera/dashboard/",
            },
            {
                "title": _("Dashboard Cuadrillas"),
                "icon": "groups",
                "link": "/operacion-minera/dashboard/cuadrillas/",
            },
            {
                "title": _("Dashboard Frentes"),
                "icon": "route",
                "link": "/operacion-minera/dashboard/frentes/",
            },
            {
                "title": _("Dashboard Vetas"),
                "icon": "diamond",
                "link": "/operacion-minera/dashboard/vetas/",
            },
        ],
    })

    # ===== VISUALIZACIÓN =====
    navigation.append({
        "title": _("Visualización"),
        "separator": True,
        "collapsible": True,
        "items": [
            {
                "title": _("Timeline Cuadrillas"),
                "icon": "timeline",
                "link": "/operacion-minera/timeline/cuadrillas/",
            },
            {
                "title": _("Calendario Operaciones"),
                "icon": "calendar_today",
                "link": "/operacion-minera/calendario/operaciones/",
            },
            {
                "title": _("Árbol de Frentes"),
                "icon": "account_tree",
                "link": "/operacion-minera/arbol/frentes/",
            },
        ],
    })

    return {"show_search": True, "show_all_applications": True, "navigation": navigation}
