# MinERP - Sistema ERP Minero

**Versión**: 1.0
**Última actualización**: 01-12-2025
**Estado**: ✅ Production-ready (configure your own domain)

## Entornos del Proyecto

### Desarrollo (Local)
**PC**: Windows - `c:\developer\minERP`
**Base de datos**: SQLite (`db.sqlite3`)
**Settings**: `minerp.settings.development`
**Ejecutar**: `python manage.py runserver`
**Puerto**: http://127.0.0.1:8000/admin/

### Producción (Servidor)
**Servidor**: cPanel con Python App (Passenger WSGI)
**URL**: https://your-domain.com
**Base de datos**: MySQL (your_database_name)
**Settings**: `minerp.settings.production`
**Deployment**: Automatizado con [deploy.sh](deploy.sh)
**Backups**: Diarios automáticos (2 AM) - retención 30 días
**Documentación completa**: Ver [docs/](docs/)

### Archivos Específicos por Entorno
**NO en Git** (usar plantillas .example):
- `.env` - Credenciales y configuración
- `.htaccess` - Configuración Apache/Passenger y mapeo de archivos estáticos
- `backup.sh` - Script de backups (solo producción)
- `passenger_wsgi.py` - WSGI de Passenger (solo producción)

## Estado del Proyecto

### Estructura de Módulos del Sistema

El sistema MinERP está organizado en 7 módulos principales accesibles desde el sidebar:

1. **Dashboard** - Dashboard general con acceso a dashboards mineros especializados
2. **Autenticación y Permisos** - Gestión de usuarios, grupos y permisos granulares
3. **Personal** - Gestión de trabajadores, cargos, sueldos y pagos
4. **Finanzas** - Socios, participaciones, cuentas, egresos y proveedores
5. **Sistema Monetario** - Monedas, tipos de cambio y transacciones
6. **Operación Minera** - Labores, frentes, vetas, cuadrillas y operaciones diarias
7. **Visualización** - Timeline, calendario y árbol jerárquico de operaciones

### Módulos Implementados ✅

#### 1. Dashboard (100% Funcional)
- **Dashboard General**: Página principal del admin
- **Dashboards Mineros** (desplegable):
  - Dashboard Principal de Operación Minera
  - Dashboard de Cuadrillas
  - Dashboard de Frentes
  - Dashboard de Vetas

#### 2. Autenticación y Permisos (100% Funcional)
- **Modelos**: PerfilUsuario, PermisoModulo
- **Características clave**:
  - Relación 1:1 Usuario ↔ Socio (opcional)
  - Permisos CRUD granulares por modelo
  - Widget filter_horizontal personalizado para asignación visual de permisos
  - Modo "Solo Lectura" para usuarios con visualización únicamente
  - Solo superadmin puede crear/editar usuarios y asignar permisos
  - **Superusers tienen bypass completo**: Permisos ilimitados sin excepciones (incluyendo eliminaciones en cascada)
  - Panel vacío para usuarios sin permisos asignados
  - Signals para auto-creación de perfil y validaciones
  - Admin Site personalizado (MinERPAdminSite) con filtrado dinámico
  - Backend de autenticación personalizado (PermisoGranularBackend)
  - Mixin automático para todos los ModelAdmin (PermisoGranularAdminMixin)
  - Fix crítico (01-12-2025): Bypass explícito en has_*_permission para superusers

#### 3. Personal (100% Funcional) 🆕
- **Modelos**: Trabajador, Cargo, HistorialSueldo, RegimenLaboral, PeriodoPagado, Pago, RegistroTrabajo, EventoLaboral, CuentaBancaria
- **Características clave**:
  - **Dashboard Proyectivo** (01-12-2025): Proyección automática de ciclos laborales
    * Método `get_ciclo_proyectado()`: Calcula nuevo ciclo cuando `fecha_retorno` ha pasado
    * Prioridad: EventoLaboral 'modificacion_subida' > fecha_retorno teórica
    * Muestra "🟢 Trabajando día X/Y (ciclo proyectado)" sin crear PeriodoPagado
    * Muestra "🔵 Descansando día X/Y (ciclo proyectado)"
    * Proyecciones se reemplazan automáticamente al crear PeriodoPagado real
  - **Sistema de Alertas de Pago** (01-12-2025):
    * Helper `obtener_trabajadores_proximos_pago()` en dashboard ejecutivo
    * Alerta 5 días antes de `fecha_inicio_descanso` proyectada
    * Solo trabajadores ACTIVO
    * Enlace directo para crear PeriodoPagado
    * Desaparición automática al crear el pago
  - **EventoLaboral renombrado**: 'regreso_pronto' → 'modificacion_subida'
    * Validación: `fecha_retorno - 10 días` hasta cualquier fecha futura
    * Migración 0017: Renombrado automático de eventos existentes
  - **regimen_aplicado**: Snapshot del régimen en PeriodoPagado
    * Evita recálculo retroactivo al cambiar régimen del trabajador
    * Migración 0015 y 0016: Campo agregado y poblado
  - Dashboard con estados calculados dinámicamente
  - Historial de sueldos como única fuente de verdad
  - Eventos laborales (jornadas extra, regadas adicionales, bonos, descuentos)
  - Cálculo proporcional para días trabajados > días de régimen
  - Validaciones robustas con signals y constraints DB

#### 4. Finanzas (100% Funcional)
- **Modelos**: Socio, Participaciones, Equipo, CuentaFinanciera, Ingreso, Egreso, Proveedor, ProductoTipico, Cuota, PagoSocio, MultaSocio
- **Características clave**:
  - Sistema de participaciones (registrales y no registrales)
  - Control tributario con tipos de documento
  - Catálogo de productos con detección de sobreprecios
  - Estados de socios calculados automáticamente

#### 5. Sistema Monetario (100% Funcional)
- **Modelos**: Moneda, TipoCambio, MonedaConfiguracion, CasaCambio, TransaccionCambio
- **APIs integradas**:
  - DeColecta (principal)
  - CurrencyAPI (backup)
- **Características**:
  - Gestión de múltiples monedas
  - Actualización automática de tipos de cambio
  - Configuración personalizada por moneda
  - Registro de casas de cambio
  - Historial completo de transacciones

#### 6. Operación Minera (100% Funcional) 🆕
- **Modelos**: Labor, FrenteTrabajo, Veta, Cuadrilla, HistorialIntegrantesCuadrilla, HistorialTurnoCuadrilla, SupervisorFrenteTrabajo, OperacionDiaria, **Alerta** 🆕
- **Características clave**:
  - **Estructura jerárquica**: Labor → Frentes → Sub-frentes (recursivo ilimitado)
  - **Cuadrillas completas**: Perforista, Ayudante, Peón 1, Peón 2
  - **Sistema de turnos**: DIA, NOCHE con rotación automática cada 10 días
  - **Operación diaria completa**: Avance, producción, leyes minerales, maquinaria, incidentes
  - **Dashboards interactivos** (Fase 4):
    - Dashboard principal con KPIs y gráficos (Chart.js 4.4.0)
    - Dashboard de cuadrillas con composición y alertas de rotación
    - Dashboard de frentes con supervisores
    - Dashboard de vetas con producción y leyes
  - **Reportes profesionales** (Fase 5):
    - PDF con ReportLab: producción diaria y mensual
    - Export Excel con django-import-export
  - **Timeline y Calendario** (Fase 6):
    - FullCalendar.js 6.1.10 para visualización de asignaciones cuadrilla-frente
    - Calendario de operaciones diarias con modal de detalles
    - API endpoints RESTful para carga dinámica
  - **Árbol Jerárquico** (Fase 7):
    - JSTree 3.3.16 con búsqueda en tiempo real
    - Iconos Font Awesome 6.5.1 por tipo de frente
    - Navegación interactiva con estados coloreados
  - **Integración con Módulos** (Fase 8) 🆕:
    - `integration.py`: Helpers para conectar Operación ↔ Personal ↔ Finanzas
    - Función `obtener_cuadrilla_actual_trabajador(trabajador)`: Cuadrilla asignada
    - Función `obtener_produccion_trabajador(trabajador, rango)`: Stats de producción
    - Función `calcular_valor_produccion_operacion(operacion)`: Valor económico en USD/PEN
    - Función `sincronizar_trabajador_con_cuadrilla()`: Asignación con validaciones
  - **Sistema de Alertas** (Fase 9) 🆕:
    - **Modelo Alerta**: Notificaciones automáticas con prioridades (CRITICA, ALTA, MEDIA, BAJA)
    - **Signals automáticos** que detectan: Cuadrillas incompletas, Frentes sin supervisor, Rotación pendiente (>10 días), Incidentes reportados
    - **Centro de Notificaciones**: Vista centralizada con filtros y estadísticas
    - **Admin Alerta**: Gestión completa con badges de estado, iconos de prioridad, acciones rápidas
    - Auto-descarte cuando se resuelve la condición

#### 7. Visualización (100% Funcional) 🆕
- **Herramientas de visualización avanzada para operaciones mineras**
- **Timeline de Cuadrillas**:
  - FullCalendar.js 6.1.10 integrado
  - Visualización de asignaciones cuadrilla-frente
  - Eventos coloreados por turno (DIA/NOCHE)
  - API endpoint: `/operacion-minera/api/eventos-cuadrillas/`
- **Calendario de Operaciones**:
  - Calendario interactivo de operaciones diarias
  - Modal con detalles completos de cada operación
  - Filtros por fecha y búsqueda
  - API endpoint: `/operacion-minera/api/eventos-operaciones/`
- **Árbol Jerárquico de Frentes**:
  - JSTree 3.3.16 con búsqueda en tiempo real
  - Iconos Font Awesome diferenciados por tipo de frente
  - Estados coloreados (ACTIVO, PARALIZADO, CERRADO)
  - Navegación expandible/colapsable
  - API endpoint: `/operacion-minera/api/arbol-frentes/`

### Módulos Pendientes 📋
- **Almacén**: Control de insumos y requerimientos
- **Inventario**: Gestión de activos y mantenimiento

## Stack Tecnológico

- **Backend**: Django 5.2+ | Python 3.11+
- **BD Desarrollo**: SQLite
- **BD Producción**: MySQL
- **Servidor**: cPanel + Passenger WSGI
- **Frontend**: Django Admin personalizado + Bootstrap 5
- **Tema Admin**: Django Unfold 0.68.0 (Tema moderno con TailwindCSS, HTMX, Alpine.js)
- **Librerías JavaScript**:
  - Chart.js 4.4.0 (Gráficos y visualización de datos)
  - FullCalendar.js 6.1.10 (Timeline y calendario de operaciones)
  - JSTree 3.3.16 (Árbol jerárquico de frentes)
  - jQuery 3.7.1 (Requerido por JSTree)
  - Font Awesome 6.5.1 (Iconos)
  - Material Symbols (Google Fonts - Iconos del sidebar)
- **Librerías Python de Reportes**:
  - django-import-export 4.3.4 (Exportación Excel/CSV)
  - openpyxl 3.1.5 (Manipulación de archivos Excel)
  - reportlab 4.2.5 (Generación de PDFs)
  - WeasyPrint 63.1 (Generación avanzada de PDFs)
- **Timezone**: America/Lima

## Django Unfold - Tema Moderno del Admin 🆕

### Descripción
Django Unfold es el tema moderno del panel de administración que reemplaza la interfaz estándar de Django Admin con un diseño profesional, moderno y altamente personalizable.

### Configuración Implementada

#### Arquitectura de Registro de Modelos
- **Custom Admin Site**: `MinERPAdminSite` hereda de `UnfoldAdminSite`
- **Registro directo**: Todos los modelos se registran explícitamente en `minerp_admin_site`
- **Sin duplicación**: Eliminada la arquitectura anterior que copiaba modelos (mejora de rendimiento)
- **Patrón de registro**:
  ```python
  # Al final de cada admin.py o __init__.py
  from apps.autenticacion.admin_site import minerp_admin_site
  minerp_admin_site.register(Model, ModelAdmin)
  ```

#### Tema y Colores
- **Paleta principal**: Purple/Violet (primary-500: #a855f7)
- **Colores configurables**: 11 tonos desde 50 (más claro) hasta 950 (más oscuro)
- **Modo oscuro**: Disponible (pendiente de activación)

#### Sidebar Personalizado (50 items totales)

**Características del Sidebar**:
- ✅ Búsqueda integrada (`show_search: True`)
- ✅ Visualización de todas las apps (`show_all_applications: True`)
- ✅ 8 secciones con grupos desplegables (`collapsible`)
- ✅ Separadores visuales entre módulos (`separator`)
- ✅ Iconos de Material Symbols para cada item
- ✅ Internacionalización con `gettext_lazy`

**Estructura del Sidebar**:

1. **Inicio** (1 item):
   - Dashboard → `dashboard`

2. **Autenticación y Permisos** (4 items):
   - Usuarios → `person` (Registro de nuevos usuarios)
   - Grupos → `group` (Gestión de grupos Django)
   - Perfiles de Usuario → `badge`
   - Permisos de Módulos → `lock`

3. **Personal** (9 items):
   - Regímenes Laborales → `schedule`
   - Cargos → `work`
   - Trabajadores → `person`
   - Historial de Sueldos → `payments`
   - Períodos Pagados → `event`
   - Pagos → `account_balance_wallet`
   - Registros de Trabajo → `assignment`
   - Eventos Laborales → `event_note`
   - Cuentas Bancarias → `account_balance`

4. **Finanzas** (13 items):
   - Socios → `person_add`
   - Participaciones Registrales → `gavel`
   - Participaciones No Registrales → `handshake`
   - Equipos → `precision_manufacturing`
   - Cuentas Financieras → `credit_card`
   - Detalles de Venta → `point_of_sale`
   - Egresos → `trending_down`
   - Proveedores → `store`
   - Productos Típicos → `inventory`
   - Productos en Egresos → `shopping_cart`
   - Cuotas → `receipt`
   - Tipos de Egreso → `category`
   - Configuración Empresa → `settings`

5. **Sistema Monetario** (5 items):
   - Monedas → `paid`
   - Tipos de Cambio → `currency_exchange`
   - Configuración de Monedas → `tune`
   - Casas de Cambio → `store`
   - Transacciones de Cambio → `swap_horiz`

6. **Operación Minera** (12 items):
   - Labores → `factory`
   - Vetas → `diamond`
   - Frentes de Trabajo → `route`
   - Cuadrillas → `groups`
   - Historial Integrantes → `person_add`
   - Historial Turnos → `schedule`
   - Calendario Cuadrillas → `calendar_month`
   - Supervisores de Frente → `supervisor_account`
   - Cruces de Veta → `merge`
   - Configuración Supervisores → `settings`
   - Operaciones Diarias → `today`
   - Alertas → `notification_important`

7. **Dashboards Mineros** (4 items):
   - Dashboard Principal → `dashboard`
   - Dashboard Cuadrillas → `groups`
   - Dashboard Frentes → `route`
   - Dashboard Vetas → `diamond`

8. **Visualización** (3 items):
   - Timeline Cuadrillas → `timeline`
   - Calendario Operaciones → `calendar_today`
   - Árbol de Frentes → `account_tree`

### Archivos Clave de Unfold

**Configuración**:
- `minerp/settings/base.py`: Configuración UNFOLD con SIDEBAR completo
- `apps/autenticacion/admin_site.py`: MinERPAdminSite hereda de UnfoldAdminSite

**Registro de Modelos**:
- `apps/autenticacion/admin.py`: PerfilUsuario, PermisoModulo, User, Group
- `apps/personal/admin.py`: 9 modelos de Personal
- `apps/finanzas/admin.py`: 13 modelos de Finanzas
- `apps/monetario/admin.py`: 5 modelos de Monetario
- `apps/operacion_minera/admin/__init__.py`: 12 modelos de Operación Minera

**Total de modelos registrados**: 43 modelos (41 MinERP + 2 Django Auth)

### Ventajas de Unfold

✅ **Interfaz moderna**: Diseño limpio y profesional con TailwindCSS
✅ **Mejor UX**: Navegación jerárquica clara con iconos visuales
✅ **Performance mejorado**: Sin duplicación de registros de modelos
✅ **Grupos desplegables**: Reduce clutter en sidebar
✅ **Búsqueda integrada**: Búsqueda rápida en sidebar
✅ **Responsive**: Diseño adaptable a móviles
✅ **Compatible**: Mantiene toda la funcionalidad de Django Admin
✅ **Permisos granulares**: Totalmente compatible con sistema de permisos MinERP

### Features Avanzados Implementados ✅

#### 1. Display Decorators (Badges y Labels)
Decoradores `@display` para mostrar badges coloridos en list_display:

```python
from unfold.decorators import display

@display(description="Estado", label=True)
def get_estado(self, obj):
    return "ACTIVO", "success"  # (texto, color)
```

**Colores disponibles**: `success` (verde), `info` (azul), `warning` (naranja), `danger` (rojo), `gray` (gris)

**Implementado en**:
- [TrabajadorAdmin](apps/personal/admin.py): Estado en tiempo real, nivel jerárquico
- [SocioAdmin](apps/finanzas/admin/socio.py): Estado socio, cuotas, cuota ingreso
- [OperacionDiariaAdmin](apps/operacion_minera/admin/operacion.py): Incidentes

#### 2. Filtros Avanzados (unfold.contrib.filters)
Filtros interactivos con inputs y rangos:

```python
from unfold.contrib.filters.admin import (
    FieldTextFilter,          # Búsqueda en texto
    RangeDateFilter,          # Rango de fechas
    RangeNumericFilter,       # Rango numérico
    RelatedDropdownFilter,    # ForeignKey dropdown
    ChoicesDropdownFilter     # CharField con choices
)

list_filter = [
    ('nombres', FieldTextFilter),
    ('fecha', RangeDateFilter),
    ('monto', RangeNumericFilter),
]
list_filter_submit = True  # Botón "Aplicar Filtros"
```

**Implementado en**: 9 modelos totales (4 Personal + 5 Finanzas)

#### 3. Tabs en Changeforms
Organización de formularios largos en pestañas:

```python
fieldsets = (
    ('Datos Personales', {
        'fields': (...),
        'classes': ['tab'],  # ← Activa pestaña
    }),
    ('Datos Laborales', {
        'fields': (...),
        'classes': ['tab'],
    }),
)
```

**Implementado en**: 5 modelos con 22 tabs totales (TrabajadorAdmin, SocioAdmin, EgresoAdmin, FrenteTrabajoAdmin, OperacionDiariaAdmin)

#### 4. Inline Tabs
Conversión de inlines en pestañas:

```python
class MiInline(TabularInline):
    model = MiModelo
    tab = True  # ← Convierte inline en pestaña
```

**Implementado en**: 6 modelos con 10 inline tabs totales

#### 5. Acciones con Formularios
Admin actions con inputs interactivos:

```python
from unfold.decorators import action

@admin.action(description="Cambiar régimen masivo")
def cambiar_regimen_masivo(self, request, queryset):
    if 'apply' in request.POST:
        form = CambiarRegimenForm(request.POST)
        if form.is_valid():
            # Procesar...
            return HttpResponseRedirect(request.get_full_path())
    else:
        form = CambiarRegimenForm()
    return render(request, 'template.html', {'form': form})
```

**Implementado en**: [TrabajadorAdmin](apps/personal/admin.py) (cambiar régimen masivo)

#### 6. Dashboard Ejecutivo
Dashboard personalizado con KPIs, gráficos y actividad:

**Configuración**:
```python
# settings/base.py
UNFOLD = {
    "DASHBOARD_CALLBACK": "apps.core.dashboard.dashboard_callback",
}
```

**Componentes**:
- ✅ 5 KPI cards con gradientes purple (01-12-2025: Agregado "Pagos Próximos")
- ✅ Gráfico Chart.js 4.4.0 (producción mensual)
- ✅ **Sistema de Alertas de Pago** (01-12-2025): Trabajadores próximos a pago en 5 días
  * Colores por urgencia: 🔴 0-1 días, 🟡 2-3 días, 🟢 4-5 días
  * Enlace directo "➕ Crear Periodo Pagado"
  * Desaparición automática al crear el pago
- ✅ Widgets de actividad (últimas operaciones y alertas)
- ✅ Diseño responsive con CSS Grid

**Archivos**:
- [apps/core/dashboard.py](apps/core/dashboard.py): Callback con queries optimizadas
- [templates/admin/index.html](templates/admin/index.html): Template personalizado

**Commits realizados**:
- `08b4ac0`: Display decorators y filtros avanzados (FASE 1)
- `546db63`: Completar filtros en Finanzas
- `32f0e4d`: Correcciones de filtros y decorators
- `e921781`: Tabs en changeforms e inlines (FASE 2)
- `e963056`: Acciones con formularios y dashboard ejecutivo (FASE 3 y 4)
- `3bd13b1`: Dashboard Proyectivo y Sistema de Alertas de Pago (01-12-2025)
- `c50b0b9`: Fix CRÍTICO permisos superuser en eliminaciones en cascada (01-12-2025)

## Reglas de Arquitectura Críticas

### Módulo Personal

#### 1. Sistema de Sueldos (ÚNICA FUENTE DE VERDAD)
```python
# HistorialSueldo es la ÚNICA fuente - Cargo NO tiene campo sueldo_base
def obtener_sueldo_vigente(cargo, fecha_pago):
    return HistorialSueldo.objects.filter(
        cargo=cargo, fecha_vigencia__lte=fecha_pago
    ).order_by('-fecha_vigencia').first().sueldo_actual
```

#### 2. Eventos Laborales
**Extienden ciclo físicamente**:
- `jornadas_extra`: Días adicionales que extienden período
- `venta_descanso`: Vende días de descanso

**Solo afectan pago (NO extienden ciclo)**:
- `doble_turno`: Máximo 1 jornada/día, requiere justificación
- `bono_temporal`: Suma al pago
- `descuento`: Resta del pago

**Actualizan fecha_ultima_subida**:
- `regreso_pronto`: Actualiza trabajador.fecha_ultima_subida

#### 3. Cálculo de Pagos
```python
sueldo_vigente = obtener_sueldo_vigente(cargo, fecha_pago)
jornada_diaria = sueldo_vigente / 30
dias_trabajados_total = regimen.dias_trabajo + sum(jornadas_extra)
pago = sueldo_vigente + (jornadas_extra * jornada_diaria) + bonos - descuentos
```

#### 4. Estados Laborales
- `ACTIVO`: Trabajando
- `RETIRADO_INCOMPLETO`: Penalización 50% si días ≤ 7
- `RETIRADO_COMPLETO`: Completó régimen
- `REINTEGRABLE`: Puede volver
- `INACTIVO`: No puede reintegrarse

### Módulo Finanzas

#### Sistema de Participaciones
```python
# Porcentaje = (registrales + no_registrales) / total_empresa * 100
# Validación: sum(participaciones_equipo) <= equipo.acciones_totales
```

#### Sistema de Egresos
- **Control tributario**: SIN_DOCUMENTO, NOTA_VENTA, BOLETA, FACTURA
- **Auto-marcado**: FACTURA → es_documento_tributario = True
- **Productos típicos**: Precio referencial, máximo, criticidad
- **Detección sobreprecios**: >20% referencial o >15% último precio

### Módulo Autenticación

#### Sistema de Permisos Granulares
```python
# Estructura
Usuario (Django) → PerfilUsuario → PermisoModulo (por cada modelo)

# Relación con Socio (opcional, 1:1)
perfil.socio → Socio de Finanzas o NULL

# Permisos por modelo
- puede_ver: Ver registros
- puede_crear: Crear nuevos
- puede_editar: Modificar existentes
- puede_eliminar: Eliminar registros
```

#### Modo Solo Lectura
- Activa `perfil.solo_lectura = True`
- **Automáticamente** desactiva: puede_crear, puede_editar, puede_eliminar
- Solo mantiene: puede_ver = True
- Signal aplica cambios a todos los permisos del usuario

#### Gestión de Usuarios
- **Solo superadmin** puede:
  - Crear usuarios
  - Editar usuarios
  - Asignar/modificar permisos
  - Ver módulo de Autenticación

- **Usuarios normales**:
  - Panel vacío sin permisos asignados
  - Solo ven módulos/modelos con permisos explícitos
  - NO pueden crear otros usuarios

#### Asignación de Permisos
1. Crear/editar usuario desde admin
2. Usar widget filter_horizontal "Permisos de Módulos"
3. Seleccionar módulo (Personal, Finanzas, Monetario)
4. Mover modelos de "Disponibles" a "Seleccionados" usando flechas
5. Marcar permisos CRUD específicos en la tabla
6. Guardar → Validaciones automáticas via signals

#### Arquitectura del Sistema de Permisos
- **Admin Site personalizado**: MinERPAdminSite con filtrado dinámico de módulos/modelos
- **Backend de autenticación**: PermisoGranularBackend sobrescribe has_perm() de Django
- **Mixin automático**: PermisoGranularAdminMixin inyectado en todos los ModelAdmin
- **Widget personalizado**: PermisosFilterHorizontalWidget con estilo filter_horizontal
- **Catálogo centralizado**: MODELOS_POR_MODULO en choices.py

### Módulo Operación Minera

#### 1. Jerarquía de Frentes (Recursiva Ilimitada)
```python
# FrenteTrabajo puede tener frente_padre (opcional)
frente = FrenteTrabajo.objects.get(codigo='FT-001')
sub_frentes = frente.sub_frentes.all()  # Related name
frente_principal = frente.frente_padre

# Property recursiva para obtener todos los sub-frentes
todos_sub_frentes = frente.obtener_todos_sub_frentes()  # Recursivo
```

#### 2. Sistema de Cuadrillas y Turnos
**Reglas de composición**:
- **Obligatorio**: 1 Perforista + 1 Ayudante + 2 Peones
- **Property**: `composicion_actual` → Diccionario con roles actuales
- **Property**: `composicion_completa` → Boolean (4 integrantes activos)
- **Turnos**: DIA/NOCHE con rotación automática cada 10 días

```python
# Obtener composición actual
cuadrilla.composicion_actual  # {'perforista': IntegranteCuadrilla, 'ayudante': ..., 'peones': [...]}
cuadrilla.composicion_completa  # True/False

# Días en turno actual
cuadrilla.dias_en_turno_actual  # Calculado desde último cambio de turno

# Frente actual asignado
cuadrilla.frente_actual  # Última OperacionDiaria registrada
```

#### 3. Vetas y Cruceros
**Regla fundamental**: Si `FrenteTrabajo.tipo_frente == 'CRUCERO'`, entonces `veta` puede ser NULL

```python
# En OperacionDiaria.clean()
if self.frente_trabajo.tipo_frente == 'CRUCERO':
    if self.veta is not None:
        raise ValidationError("Un crucero NO debe tener veta asignada")
else:
    if self.veta is None:
        raise ValidationError("Todos los frentes (excepto cruceros) requieren veta")
```

#### 4. Operación Diaria (Registro Completo)
**Campos obligatorios**:
- Identificación: `fecha`, `turno`, `cuadrilla`, `frente_trabajo`
- Producción: `toneladas_mineral`, `toneladas_desmonte`
- Avance: `avance_metros_lineales` (vertical opcional)
- Potencia: `potencia_veta_metros`

**Campos opcionales**:
- Leyes minerales: `ley_oro_gpt`, `ley_plata_gpt`, `ley_cobre/plomo/zinc_porcentaje`
- Maquinaria: `perforadora_utilizada`, `winche_utilizado`, etc.
- Incidentes: `hubo_incidentes`, `descripcion_incidentes`

**Properties calculadas**:
```python
operacion.produccion_total  # mineral + desmonte
operacion.ratio_mineral_desmonte  # mineral / desmonte
operacion.rendimiento_avance  # avance / produccion_total
operacion.valor_estimado_oro  # ley * mineral
operacion.valor_estimado_plata  # ley * mineral
```

#### 5. Dashboards y Reportes
**URLs disponibles**:
- `/operacion-minera/dashboard/` → Dashboard principal
- `/operacion-minera/dashboard/cuadrillas/` → Dashboard cuadrillas
- `/operacion-minera/dashboard/frentes/` → Dashboard frentes
- `/operacion-minera/dashboard/vetas/` → Dashboard vetas
- `/operacion-minera/timeline/cuadrillas/` → Timeline con FullCalendar
- `/operacion-minera/calendario/operaciones/` → Calendario de operaciones
- `/operacion-minera/arbol/frentes/` → Árbol jerárquico con JSTree
- `/operacion-minera/reportes/produccion-diaria/?fecha=YYYY-MM-DD` → PDF diario
- `/operacion-minera/reportes/produccion-mensual/?mes=M&ano=AAAA` → PDF mensual

**API Endpoints** (JSON):
- `/operacion-minera/api/eventos-cuadrillas/` → Eventos para FullCalendar (asignaciones)
- `/operacion-minera/api/eventos-operaciones/` → Eventos para FullCalendar (operaciones)
- `/operacion-minera/api/arbol-frentes/` → Estructura jerárquica para JSTree

## Reglas HACER SIEMPRE ✅

- Dashboard con estados en tiempo real
- Fechas calculadas dinámicamente (NO almacenar)
- `obtener_sueldo_vigente()` para sueldos
- Validaciones en múltiples niveles (clean, signals, DB constraints)
- Properties para datos calculables
- Nomenclatura en español
- Timezone America/Lima

## Reglas NO HACER JAMÁS ❌

- NO acceder directo a `cargo.sueldo_base` (NO existe)
- NO calcular sueldos sin `obtener_sueldo_vigente()`
- NO crear Cargo sin HistorialSueldo
- NO almacenar fechas calculables
- NO duplicar información de relaciones
- NO modificar pagos históricos
- NO eliminar modelos con datos
- NO hardcodear valores configurables

## Validaciones (3 Niveles)

### Nivel 1: Modelo (clean())
```python
def clean(self):
    if self.monto <= 0:
        raise ValidationError("Monto debe ser mayor a cero")
```

### Nivel 2: Signals (post_save, pre_save)
```python
@receiver(post_save, sender=EventoLaboral)
def actualizar_periodo(sender, instance, **kwargs):
    instance.periodo_relacionado.recalcular_totales()
```

### Nivel 3: Base de Datos
```python
class Meta:
    constraints = [
        models.UniqueConstraint(...)
    ]
    indexes = [
        models.Index(...)
    ]
```

## Flujo de Trabajo Desarrollo → Producción

### 1. Desarrollo Local (Windows)
```bash
# Activar entorno virtual
cd c:\developer\minERP
venv_minerp\Scripts\activate

# Trabajar normalmente (usa SQLite automáticamente)
python manage.py runserver
python manage.py makemigrations
python manage.py migrate

# NO necesitas cambiar NADA en el código
# Django usa development.py automáticamente
```

### 2. Commit y Push
```bash
git add .
git commit -m "Descripción de cambios"
git push origin main
```

### 3. Deployment a Producción (Servidor)
```bash
ssh usuario@servidor
cd ~/minerp
bash deploy.sh
# El script automáticamente:
# - Actualiza código desde Git
# - Preserva archivos del servidor (.env, .htaccess, backup.sh, passenger_wsgi.py)
# - Aplica migraciones en MySQL
# - Recolecta static files (collectstatic)
# - Reinicia la app
```

### 📌 IMPORTANTE: Archivos Estáticos en Producción

#### Configuración requerida:
1. **`.env`**: Debe tener `STATIC_ROOT=/home/your-cpanel-user/__apps__/minerp/staticfiles`
2. **`.htaccess`**: Debe mapear `/static/` → `staticfiles/` (ver `.htaccess.example`)
3. **`collectstatic`**: Ejecutar después de cada deploy que modifique archivos estáticos

#### Cómo funcionan los archivos estáticos:
- **En desarrollo**: Django sirve automáticamente con `DEBUG=True`
- **En producción**: Apache/Passenger sirve directamente desde `staticfiles/`
- **STATIC_URL**: `/static/` (URL desde donde el navegador descarga)
- **STATIC_ROOT**: `/home/.../staticfiles/` (carpeta física en el servidor)

#### Si los estilos no cargan en producción:
1. Verificar que `.htaccess` tenga las reglas de reescritura
2. Ejecutar `python manage.py collectstatic --noinput`
3. Verificar permisos: `chmod -R 755 staticfiles/`
4. Reiniciar Python App en cPanel
5. Probar URL directa: `https://your-domain.com/static/admin/css/base.css`

### 4. Verificar Producción
```bash
# Revisar logs
tail -f ~/logs/minerp.log
grep ERROR ~/logs/minerp.log

# Verificar URL
curl -I https://your-domain.com/admin/
```

### 5. Rollback (si algo falla)
```bash
cd ~/minerp
git log --oneline -10
git reset --hard <hash-commit-anterior>
touch tmp/restart.txt
```

### Backup Manual (Producción)
```bash
bash ~/minerp/backup.sh
ls -lh ~/backups/minerp/
```

## Estructura del Proyecto

```
minerp/
├── apps/
│   ├── autenticacion/     # Sistema de permisos granulares
│   │   ├── admin.py       # PerfilUsuarioAdmin con widget personalizado
│   │   ├── admin_site.py  # MinERPAdminSite (filtrado dinámico)
│   │   ├── admin_mixins.py # PermisoGranularAdminMixin
│   │   ├── backends.py    # PermisoGranularBackend
│   │   ├── widgets.py     # PermisosFilterHorizontalWidget
│   │   ├── choices.py     # MODELOS_POR_MODULO (catálogo)
│   │   ├── register_models.py # Registro automático con mixin
│   │   └── signals.py     # Auto-creación de perfiles
│   ├── personal/         # Módulo de Personal
│   ├── finanzas/         # Módulo de Finanzas
│   ├── monetario/        # Sistema de tipos de cambio
│   └── operacion_minera/ # Módulo de Operación Minera 🆕
│       ├── models/       # Modelos (Labor, FrenteTrabajo, Veta, Cuadrilla, OperacionDiaria)
│       ├── admin/        # Admins organizados por entidad
│       ├── views.py      # Dashboards y vistas (Fases 4, 6, 7)
│       ├── reports.py    # Generación de reportes PDF (Fase 5)
│       ├── urls.py       # URLs del módulo
│       └── templates/operacion_minera/
│           ├── dashboard.html              # Dashboard principal (Chart.js)
│           ├── dashboard_cuadrillas.html   # Dashboard cuadrillas
│           ├── dashboard_frentes.html      # Dashboard frentes
│           ├── dashboard_vetas.html        # Dashboard vetas
│           ├── timeline_cuadrillas.html    # Timeline FullCalendar
│           ├── calendario_operaciones.html # Calendario operaciones
│           └── arbol_frentes.html          # Árbol jerárquico JSTree
├── minerp/
│   ├── settings/
│   │   ├── base.py       # Configuración base
│   │   ├── development.py # Desarrollo
│   │   └── production.py  # Producción
│   └── urls.py           # Incluye operacion_minera.urls
├── docs/                 # Documentación
│   ├── DEPLOYMENT.md
│   ├── DEPLOY_STATIC_FILES.md # Guía archivos estáticos
│   ├── SECURITY_CHECKLIST.md
│   ├── QUICK_REFERENCE.md
│   └── README_DEPLOYMENT.md
├── deploy.sh            # Script de deployment
├── .htaccess.example    # Plantilla Apache/Passenger
├── backup.sh.example    # Plantilla de backup
├── passenger_wsgi.py.example # WSGI para Passenger
├── requirements.txt     # Incluye Chart.js, FullCalendar, JSTree (CDN)
├── .env.example        # Variables de entorno
└── .gitignore
```

## Seguridad

### Archivos Protegidos
- Vouchers: `private_media/vouchers/`
- Documentos tributarios: `private_media/egresos/documentos/`
- Servir: Vistas personalizadas con autenticación

### Variables de Entorno (.env)
```bash
DEBUG=False
SECRET_KEY=<generar-clave-secreta>
DB_NAME=nombre_bd
DB_USER=usuario_bd
DB_PASSWORD=contraseña_bd
STATIC_ROOT=/ruta/staticfiles
```

### Scripts con Datos Sensibles
- `backup.sh` → En .gitignore (usar .example como plantilla)
- `.htaccess` → En .gitignore (usar .example como plantilla)
- `passenger_wsgi.py` → En .gitignore (usar .example como plantilla)
- `.env*` → En .gitignore
- Credenciales → Solo en servidor

## Separación de Entornos (Desarrollo vs Producción)

### ¿Cómo funciona?

Django detecta automáticamente el entorno mediante la variable `DJANGO_SETTINGS_MODULE`:

**Desarrollo (Local)**:
- Archivo: `minerp/settings/development.py`
- Base de datos: SQLite (`db.sqlite3`)
- Debug: `DEBUG = True`
- Archivos estáticos: Servidos por Django
- No requiere .env (usa valores por defecto)

**Producción (Servidor)**:
- Archivo: `minerp/settings/production.py`
- Base de datos: MySQL (credenciales desde .env)
- Debug: `DEBUG = False`
- Archivos estáticos: Servidos por Passenger
- Requiere .env con credenciales

### ¿Necesito cambiar código entre entornos?

**NO** - El sistema está diseñado para NO requerir cambios:

1. **Modelos** → Iguales en ambos entornos
2. **Vistas** → Iguales en ambos entornos
3. **Admin** → Iguales en ambos entornos
4. **Migraciones** → Se crean en desarrollo, se aplican en producción

### Workflow Recomendado

```bash
# LOCAL: Desarrollar nueva funcionalidad
python manage.py makemigrations  # Crea migración
python manage.py migrate          # Aplica en SQLite
python manage.py runserver        # Prueba local

# LOCAL: Commit y push
git add .
git commit -m "Nueva funcionalidad X"
git push origin main

# SERVIDOR: Deploy automático
bash deploy.sh  # Aplica migraciones en MySQL automáticamente
```

### Bases de Datos Separadas

**Ventajas**:
- ✅ Desarrollo NO afecta datos de producción
- ✅ Puedes experimentar libremente en local
- ✅ Migraciones se prueban primero en SQLite
- ✅ Datos de producción están seguros

**Consideraciones**:
- Los datos de desarrollo (SQLite) y producción (MySQL) son diferentes
- Si necesitas datos de producción en local, hacer backup/restore manual
- Usuarios/passwords son diferentes en cada entorno

## Comandos Útiles

### Desarrollo (Local)
```bash
# Activar entorno
venv_minerp\Scripts\activate      # Windows
source venv_minerp/bin/activate   # Linux/Mac

# Comandos cotidianos
python manage.py runserver
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py shell

# Testing
python manage.py check
python manage.py test
```

### Producción (Servidor)
```bash
# Deployment completo
bash deploy.sh

# Comandos manuales (si es necesario)
python manage.py migrate --settings=minerp.settings.production
python manage.py collectstatic --settings=minerp.settings.production --noinput
python manage.py createsuperuser --settings=minerp.settings.production

# Reiniciar app
touch tmp/restart.txt
```

## Progreso de Implementación

### Módulo 6: Operación Minera ✅ COMPLETO
- [x] **Fase 1**: Modelos base (Labor, FrenteTrabajo, Veta)
- [x] **Fase 2**: Cuadrillas y Maquinaria
- [x] **Fase 3**: Operación Diaria
- [x] **Fase 4**: Dashboard con KPIs y Chart.js
- [x] **Fase 5**: Reportes PDF y exportación Excel
- [x] **Fase 6**: Timeline y Calendario con FullCalendar.js
- [x] **Fase 7**: Árbol Jerárquico con JSTree
- [x] **Fase 8**: Integración con Personal/Finanzas 🆕
- [x] **Fase 9**: Sistema de Alertas y Notificaciones 🆕
- [x] **Fase 10**: Validaciones y Mejoras de UX (optimizaciones aplicadas) 🆕

### Próximos Módulos
- [ ] **Módulo Almacén**: Control de insumos y requerimientos
- [ ] **Módulo Inventario**: Gestión de activos y mantenimiento
- [ ] **Integración SUNAT**: Facturas electrónicas

---

**Desarrollador**: José María Núñez
**Framework**: Django 5.2+
**Python**: 3.11+
**Documentación**: [docs/](docs/)
