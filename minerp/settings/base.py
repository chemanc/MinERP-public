"""
Configuración base para MinERP
"""

import os
from pathlib import Path
from decouple import config
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = config('SECRET_KEY', default='change-me-generate-a-new-secret-key')

# Application definition
DJANGO_APPS = [
    'unfold',  # Django Unfold DEBE IR ANTES de django.contrib.admin
    'unfold.contrib.filters',
    'unfold.contrib.forms',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

THIRD_PARTY_APPS = [
    'import_export',  # Django Import-Export para exportación Excel/CSV
]

LOCAL_APPS = [
    'apps.core.apps.CoreConfig',  # Multi-tenant y funcionalidades core
    'apps.autenticacion.apps.AutenticacionConfig',  # Sistema de permisos
    'apps.personal.apps.PersonalConfig',
    'apps.finanzas.apps.FinanzasConfig',
    'apps.monetario.apps.MonetarioConfig',
    'apps.operacion_minera.apps.OperacionMineraConfig',  # Gestión de operaciones mineras
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'apps.core.middleware.EmpresaMiddleware',  # Multi-tenant middleware
]

ROOT_URLCONF = 'minerp.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'apps.core.context_processors.empresa_context',  # Multi-tenant context
            ],
        },
    },
]

WSGI_APPLICATION = 'minerp.wsgi.application'

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Authentication backends
AUTHENTICATION_BACKENDS = [
    'apps.autenticacion.backends.PermisoGranularBackend',  # Sistema de permisos personalizado
    'django.contrib.auth.backends.ModelBackend',  # Backend estándar de Django
]

# Silenciar system checks falsos positivos
# admin.E410 es un falso positivo cuando se usa UnfoldAdminSite personalizado
# El SessionMiddleware SÍ está configurado correctamente en MIDDLEWARE
SILENCED_SYSTEM_CHECKS = [
    'admin.E410',
]

# Internacionalización
LANGUAGE_CODE = 'es-pe'
TIME_ZONE = 'America/Lima'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Private media (vouchers y documentos sensibles)
PRIVATE_MEDIA_ROOT = BASE_DIR / 'private_media'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# APIs externas
DECOLECTA_API_TOKEN = config('DECOLECTA_API_TOKEN', default='')
CURRENCYAPI_TOKEN = config('CURRENCYAPI_TOKEN', default='')

# Configuración específica MinERP
MINERP_CONFIG = {
    'CICLO_ESTANDAR_DIAS': 30,  # Siempre 30 días para cálculo de jornada
    'PLAZO_PAGO_CUOTAS_DIAS': 3,  # 3 días para pago de cuotas de socios
    'PENALIZACION_RETIRO_TEMPRANO': 0.5,  # 50% para retiros <= 7 días
    # Configuración módulo Finanzas
    'MONTO_MULTA_FIJO': 50.00,  # Monto fijo de multa por cuota vencida
    'ACCIONES_REGISTRALES_TOTALES': 100,  # Total de acciones registrales de la empresa
    'SALDO_MINIMO_ALERTA': 1000.00,  # Saldo mínimo para alertas en cuentas
    'TIPOS_CUENTAS_PREDETERMINADAS': [
        'CAJA_PERSONAL',
        'CAJA_GASTOS_OPERATIVOS',
        'CUENTA_GENERAL'
    ],
}

# ==============================================================================
# DJANGO UNFOLD - Configuración del Tema Moderno
# ==============================================================================

UNFOLD = {
    "SITE_TITLE": "MinERP",
    "SITE_HEADER": "MinERP - Administración",
    "SITE_URL": "/",
    "DASHBOARD_CALLBACK": "apps.core.dashboard.dashboard_callback",

    "COLORS": {
        "primary": {
            "50": "250 245 255",
            "100": "243 232 255",
            "200": "233 213 255",
            "300": "216 180 254",
            "400": "192 132 252",
            "500": "168 85 247",
            "600": "147 51 234",
            "700": "126 34 206",
            "800": "107 33 168",
            "900": "88 28 135",
            "950": "59 7 100",
        },
    },

    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": True,
        "navigation": [
            # ===== DASHBOARD PRINCIPAL =====
            {
                "title": _("Inicio"),
                "items": [
                    {
                        "title": _("Dashboard"),
                        "icon": "dashboard",
                        "link": reverse_lazy("admin:index"),
                    },
                ],
            },

            # ===== MÓDULO AUTENTICACIÓN =====
            {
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
                    {
                        "title": _("Empresas"),
                        "icon": "domain",
                        "link": reverse_lazy("admin:core_empresa_changelist"),
                    },
                    {
                        "title": _("Accesos a Empresas"),
                        "icon": "vpn_key",
                        "link": reverse_lazy("admin:core_accesoempresa_changelist"),
                    },
                ],
            },

            # ===== MÓDULO PERSONAL =====
            {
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
            },

            # ===== MÓDULO FINANZAS =====
            {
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
                        "title": _("Cuotas"),
                        "icon": "receipt",
                        "link": reverse_lazy("admin:finanzas_cuota_changelist"),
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
            },

            # ===== MÓDULO MONETARIO =====
            {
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
            },

            # ===== MÓDULO OPERACIÓN MINERA =====
            {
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
                        "title": _("Frentes de Trabajo"),
                        "icon": "route",
                        "link": reverse_lazy("admin:operacion_minera_frentetrabajo_changelist"),
                    },
                    {
                        "title": _("Vetas"),
                        "icon": "diamond",
                        "link": reverse_lazy("admin:operacion_minera_veta_changelist"),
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
                        "title": _("Configuración Supervisores"),
                        "icon": "settings",
                        "link": reverse_lazy("admin:operacion_minera_configuracionsupervisores_changelist"),
                    },
                    {
                        "title": _("Cruces de Veta"),
                        "icon": "merge",
                        "link": reverse_lazy("admin:operacion_minera_cruceveta_changelist"),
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
            },

            # ===== DASHBOARDS OPERACIÓN MINERA =====
            {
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
            },

            # ===== VISUALIZACIÓN OPERACIÓN MINERA =====
            {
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
            },
        ],
    },
}