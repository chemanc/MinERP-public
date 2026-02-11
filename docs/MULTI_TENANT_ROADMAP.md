# Roadmap: Implementación Multi-Tenant MinERP

**Branch**: `multi-tenant-new`
**Fecha inicio**: 06-11-2025
**Última actualización**: 06-11-2025 20:30
**Estado actual**: FLUJO DE CHECKOUT IMPLEMENTADO ✅ (FASE 2.5 COMPLETADA)

---

## 🔥 ESTADO ACTUAL - SESIÓN 06/11/2025

### ✅ COMPLETADO HOY (Commits realizados):

1. **`59c6f02`** - Infraestructura multi-tenant base (FASE 1)
2. **`ccdf377`** - Landing page y templates (FASE 2)
3. **`6410a9b`** - Fix SessionMiddleware y circular imports
4. **`8d0f607`** - Fix campos dashboard (descartada → auto_descartada)
5. **`9e8f7cb`** - Roadmap multi-tenant
6. **`b3cdc93`** - ⭐ **FLUJO DE CHECKOUT CORRECTO (CRÍTICO)** ⭐

### 🎯 FLUJO DE CHECKOUT IMPLEMENTADO (Lo más importante):

**El sistema ahora funciona correctamente según especificaciones**:

✅ **TODOS los usuarios (incluido superadmin) deben hacer CHECKOUT**
✅ **Superadmin ve opción "🌐 TODAS LAS EMPRESAS"** con diseño gradiente purple
✅ **Usuario con 1 empresa**: Auto-checkout automático → Dashboard
✅ **Usuario con múltiples empresas**: Selector manual → Checkout → Dashboard
✅ **>10 empresas**: Buscador activado en selector
✅ **Middleware redirige a `/seleccionar-empresa/`** si no hay checkout
✅ **Middleware maneja `empresa_id='todas'`** para superadmin
✅ **Vista `cambiar_empresa`** limpia checkout y redirige a selector
✅ **Template actualizado** con opción "TODAS LAS EMPRESAS"

### 📋 PENDIENTE PARA PRÓXIMA SESIÓN:

**ALTA PRIORIDAD**:
1. **Widget de empresa en header** - Rediseñar con lógica de checkout (botón "Cambiar Empresa")
2. **Recuperar branding** "MinERP - Administración" que desapareció
3. **Filtrar sidebar** - Empresas/Usuarios solo para superadmin
4. **Aplicar EmpresaFilterMixin** a TODOS los admins de Personal (9 modelos)
5. **Implementar formfield_for_foreignkey** en admins críticos

**MEDIA PRIORIDAD**:
6. Testing completo del flujo de checkout
7. FASE 3: Migrar Finanzas (13 modelos)

### 🔧 ARCHIVOS CLAVE MODIFICADOS HOY:

**Core del sistema**:
- `apps/core/views.py` - Lógica de checkout completa
- `apps/core/middleware.py` - Manejo de empresa_id='todas' y redirección
- `apps/core/urls.py` - URL cambiar-empresa sin parámetro
- `templates/core/seleccionar_empresa.html` - Opción "TODAS LAS EMPRESAS"
- `apps/core/dashboard.py` - Fix campos auto_descartada

**Estado de la BD** (SQLite):
- 2 empresas
- 2 usuarios con accesos
- Personal ya tiene campo `empresa` migrado
- Finanzas/Monetario/Operación pendientes de migración

---

## Resumen del Proyecto

Implementar sistema multi-tenant completo en MinERP que permita:
- Superadmin con acceso total a todas las empresas
- Usuarios regulares con acceso a una o múltiples empresas
- Selección de empresa activa (checkout) post-login
- Filtrado automático de todos los datos por empresa activa
- Validación estricta en save_model() para asignar empresa correctamente

---

## FASES COMPLETADAS ✅

### FASE 1: Infraestructura Base ✅
**Commit**: `59c6f02` - "Feat: Implementar infraestructura multi-tenant (FASE 1)"

**Archivos copiados del branch `multi-tenant`** (24 archivos):

**Modelos Core**:
- `apps/core/models/empresa.py` - Modelo Empresa (nombre, RUC, color, activa)
- `apps/core/models/acceso_empresa.py` - Relación Usuario ↔ Empresa
- `apps/core/models/__init__.py` - Exports de modelos

**Admin**:
- `apps/core/admin/__init__.py` - Registro de EmpresaAdmin y AccesoEmpresaAdmin
- `apps/core/admin/empresa.py` - Admin de Empresa
- `apps/core/admin/acceso_empresa.py` - Admin de AccesoEmpresa

**Middleware y Context**:
- `apps/core/middleware.py` - EmpresaMiddleware (inyecta `request.empresa_actual`)
- `apps/core/context_processors.py` - Provee `empresa_activa` y `empresas_disponibles` a templates

**Mixins**:
- `apps/core/mixins.py` - EmpresaFilterMixin con 7 métodos clave

**Views y URLs**:
- `apps/core/views.py` - Vistas landing, selector, sin_empresas
- `apps/core/urls.py` - URLs de Core

**Widgets y Sidebar**:
- `apps/core/widgets.py` - EmpresaSelectorWidget para header
- `apps/core/sidebar.py` - SIDEBAR_ITEMS para Unfold

**Templates**:
- `templates/unfold/components/header/search.html`
- `templates/unfold/layouts/base.html`
- `templates/unfold/layouts/navigation.html`

**Dashboard**:
- `apps/core/dashboard.py` - Dashboard callback con KPIs

**Migraciones**:
- `apps/core/migrations/0001_initial.py`
- `apps/core/migrations/0002_alter_empresa_color_principal.py`

**Configuración actualizada**:
- `minerp/settings/base.py`:
  - Agregado `apps.core.apps.CoreConfig` a INSTALLED_APPS
  - Agregado `EmpresaMiddleware` a MIDDLEWARE
  - Agregado `empresa_context` a context_processors
  - Agregado `SILENCED_SYSTEM_CHECKS = ['admin.E410']`
- `minerp/urls.py`:
  - Agregado `path('', include('apps.core.urls'))`

**Migraciones aplicadas**:
```bash
python manage.py migrate core --skip-checks
```

---

### FASE 2: Templates Multi-Tenant ✅
**Commit**: `ccdf377` - "Feat: Crear landing page y templates multi-tenant (FASE 2)"

**Templates creados** (3 archivos):

1. **`templates/core/landing.html`**:
   - Landing page profesional con gradiente purple
   - 6 tarjetas de beneficios del sistema
   - Botón "Ir al Panel de Administración"
   - Diseño responsive y moderno

2. **`templates/core/seleccionar_empresa.html`**:
   - Selector de empresa post-login
   - Búsqueda en tiempo real (solo si >10 empresas)
   - Tarjetas con color identificatorio de cada empresa
   - JavaScript para selección y filtrado
   - Diseño responsive

3. **`templates/core/sin_empresas.html`**:
   - Página de error para usuarios sin acceso a empresas
   - Muestra usuario y email actual
   - Botón para cerrar sesión
   - Diseño limpio y profesional

---

### CORRECCIONES APLICADAS ✅

**Commit**: `6410a9b` - "Fix: Corregir SessionMiddleware y importaciones circulares"

**Problemas resueltos**:
1. **SessionMiddleware path incorrecto**:
   - Antes: `'django.contrib.sessions.SessionMiddleware'`
   - Después: `'django.contrib.sessions.middleware.SessionMiddleware'`

2. **Circular import en middleware**:
   - Movidas importaciones de modelos dentro de `__call__()`
   - Lazy loading para evitar dependencias circulares

**Commit**: `8d0f607` - "Fix: Corregir nombres de campos en dashboard"

**Problemas resueltos**:
1. **Campo `descartada` no existe en Alerta**:
   - Línea 47: `descartada=False` → `auto_descartada=False`
   - Línea 80: `descartada=False` → `auto_descartada=False`
   - Línea 80: `fecha_creacion` → `fecha_generacion`

---

## ESTADO ACTUAL DEL SISTEMA ✅

### Funcionalidades Verificadas:
- ✅ Servidor Django ejecutándose sin errores
- ✅ Dashboard cargando con KPIs correctos
- ✅ Landing page accesible en `/`
- ✅ Login → Selector de empresa → Dashboard (flujo completo)
- ✅ Cambio entre empresas funcionando
- ✅ Superadmin puede ver "Todas las empresas"
- ✅ Filtrado básico por empresa en Personal

### URLs Funcionales:
- `/` - Landing page
- `/admin/` - Dashboard principal
- `/admin/login/` - Login
- `/seleccionar-empresa/` - Selector de empresa
- `/sin-empresas/` - Página de error

### Base de Datos (SQLite):
- 2 empresas registradas
- 2 usuarios con accesos
- 1 trabajador
- 5 socios
- Módulo Personal ya migrado

---

## FASES PENDIENTES 📋

### FASE 3: Migrar Módulo Finanzas
**Objetivo**: Agregar campo `empresa` a todos los modelos de Finanzas

**Modelos a migrar** (13 modelos):
1. Socio
2. ParticipacionRegistral
3. ParticipacionNoRegistral
4. Equipo
5. CuentaFinanciera
6. DetalleVenta
7. Egreso
8. Proveedor
9. ProductoTipico
10. ProductoEnEgreso
11. Cuota
12. TipoEgreso
13. ConfiguracionEmpresa

**Pasos por modelo**:
1. **Migración 1**: Agregar campo `empresa` (nullable=True)
   ```python
   empresa = models.ForeignKey(
       'core.Empresa',
       on_delete=models.PROTECT,
       related_name='%(class)s_set',
       verbose_name='Empresa',
       null=True,  # Temporal
       blank=True
   )
   ```

2. **Migración 2**: Poblar campo `empresa` con empresa por defecto
   ```python
   def poblar_empresa(apps, schema_editor):
       Modelo = apps.get_model('finanzas', 'ModeloName')
       Empresa = apps.get_model('core', 'Empresa')
       empresa_default = Empresa.objects.first()
       Modelo.objects.update(empresa=empresa_default)
   ```

3. **Migración 3**: Hacer campo `empresa` obligatorio (NOT NULL)
   ```python
   empresa = models.ForeignKey(
       'core.Empresa',
       on_delete=models.PROTECT,
       related_name='%(class)s_set',
       verbose_name='Empresa',
       null=False,  # Ya obligatorio
       blank=False
   )
   ```

4. **Actualizar Admin**: Agregar `EmpresaFilterMixin` a cada ModelAdmin
   ```python
   from apps.core.mixins import EmpresaFilterMixin

   class SocioAdmin(EmpresaFilterMixin, UnfoldModelAdmin):
       # ... resto del admin
   ```

5. **Actualizar formfield_for_foreignkey**: Filtrar FKs por empresa
   ```python
   def formfield_for_foreignkey(self, db_field, request, **kwargs):
       if db_field.name == 'trabajador':
           if hasattr(request, 'empresa_actual') and request.empresa_actual:
               kwargs['queryset'] = Trabajador.objects.filter(
                   empresa=request.empresa_actual
               )
       return super().formfield_for_foreignkey(db_field, request, **kwargs)
   ```

**Comandos**:
```bash
# Por cada modelo:
python manage.py makemigrations finanzas --skip-checks
python manage.py migrate finanzas --skip-checks

# Commit por modelo o por grupo de modelos relacionados
git add .
git commit -m "Feat: Migrar [ModeloX, ModeloY] a multi-tenant"
```

**Estimación**: 2-3 horas

---

### FASE 4: Migrar Módulo Monetario
**Objetivo**: Decidir estrategia para Moneda/TipoCambio

**Decisión requerida**: ¿Son las monedas globales o por empresa?

**Opción A**: Monedas globales (compartidas entre empresas)
- Mantener Moneda y TipoCambio sin campo `empresa`
- Solo migrar: MonedaConfiguracion, CasaCambio, TransaccionCambio

**Opción B**: Monedas por empresa (cada empresa gestiona sus monedas)
- Migrar todos los 5 modelos
- Permitir que cada empresa configure sus propias monedas

**Modelos candidatos** (3-5 modelos según decisión):
1. Moneda (¿global o por empresa?)
2. TipoCambio (¿global o por empresa?)
3. MonedaConfiguracion (definitivamente por empresa)
4. CasaCambio (definitivamente por empresa)
5. TransaccionCambio (definitivamente por empresa)

**Pasos**: Igual que FASE 3 (3 migraciones por modelo + actualizar admin)

**Estimación**: 1-2 horas

---

### FASE 5: Migrar Módulo Operación Minera
**Objetivo**: Agregar campo `empresa` a todos los modelos operativos

**Modelos a migrar** (12 modelos):
1. Labor
2. Veta
3. FrenteTrabajo
4. Cuadrilla
5. IntegranteCuadrilla (via HistorialIntegrantesCuadrilla)
6. HistorialIntegrantesCuadrilla
7. HistorialTurnoCuadrilla
8. SupervisorFrenteTrabajo
9. CruceVeta
10. ConfiguracionSupervisores
11. OperacionDiaria
12. Alerta

**Consideraciones especiales**:
- **Dashboards**: Actualizar queries para filtrar por empresa
- **APIs (JSON)**: Filtrar eventos de FullCalendar por empresa
- **Reportes PDF**: Incluir solo datos de empresa activa
- **Árbol jerárquico**: Filtrar frentes por empresa

**Pasos**: Igual que FASE 3 + actualizar vistas y APIs

**Estimación**: 3-4 horas

---

### FASE 6: Testing Integral y Validaciones
**Objetivo**: Probar exhaustivamente todos los flujos multi-tenant

**Casos de prueba**:

1. **Flujo de Login y Selección**:
   - [ ] Superadmin → Dashboard directo
   - [ ] Usuario con 1 empresa → Dashboard directo
   - [ ] Usuario con múltiples empresas → Selector
   - [ ] Usuario con >10 empresas → Selector con búsqueda
   - [ ] Usuario sin empresas → Página sin_empresas

2. **Filtrado de Querysets**:
   - [ ] List views muestran solo datos de empresa activa
   - [ ] Superadmin puede ver todas las empresas
   - [ ] Cambio de empresa actualiza listados

3. **Guardado de Modelos (CRÍTICO)**:
   - [ ] Crear registro asigna empresa_actual automáticamente
   - [ ] Editar registro mantiene empresa original
   - [ ] No se puede crear sin empresa seleccionada
   - [ ] Validación en save_model() funciona correctamente

4. **ForeignKeys Filtrados**:
   - [ ] Socio solo muestra trabajadores de su empresa
   - [ ] Egreso solo muestra proveedores de su empresa
   - [ ] Operación solo muestra cuadrillas de su empresa
   - [ ] Cuadrilla solo muestra trabajadores de su empresa

5. **Inlines Filtrados**:
   - [ ] Historial de sueldos filtrado por empresa
   - [ ] Participaciones filtradas por empresa
   - [ ] Integrantes de cuadrilla filtrados por empresa

6. **Dashboards**:
   - [ ] KPIs muestran datos de empresa activa
   - [ ] Gráficos filtran por empresa
   - [ ] Actividad reciente de empresa activa

7. **Permisos**:
   - [ ] Usuario solo ve empresas asignadas
   - [ ] Usuario no puede acceder a datos de otras empresas
   - [ ] Superadmin tiene acceso total

**Herramientas de testing**:
```bash
# Crear datos de prueba
python manage.py shell
>>> from apps.core.models import Empresa, AccesoEmpresa
>>> from django.contrib.auth.models import User
>>> # Crear empresas y accesos de prueba

# Probar con diferentes usuarios
# - admin (superuser)
# - usuario_empresa1 (solo Empresa 1)
# - usuario_multiple (Empresa 1 y 2)
```

**Estimación**: 2-3 horas

---

### FASE 7: Optimizaciones y Mejoras UX
**Objetivo**: Pulir la experiencia de usuario multi-tenant

**Mejoras propuestas**:

1. **Header Empresa Activa**:
   - [ ] Mostrar nombre de empresa activa en header
   - [ ] Botón rápido para cambiar empresa
   - [ ] Indicador visual del color de empresa

2. **Breadcrumbs con Empresa**:
   - [ ] Incluir empresa en breadcrumbs de changeforms
   - [ ] Mostrar empresa en títulos de páginas

3. **Filtros Rápidos**:
   - [ ] Filtro "Mi empresa" vs "Todas" en listados
   - [ ] Shortcuts de teclado para cambiar empresa

4. **Dashboard Personalizado**:
   - [ ] Widget de "Empresa Activa" con estadísticas
   - [ ] Comparativas entre empresas (solo superadmin)

5. **Validaciones Mejoradas**:
   - [ ] Mensajes de error más descriptivos
   - [ ] Confirmación al cambiar empresa (si hay forms sin guardar)

6. **Performance**:
   - [ ] Indexes en campo `empresa` de todos los modelos
   - [ ] Select_related/prefetch_related optimizados
   - [ ] Caché de empresa activa en sesión

**Estimación**: 2-3 horas

---

### FASE 8: Documentación y Deploy
**Objetivo**: Documentar cambios y preparar para producción

**Tareas**:

1. **Actualizar CLAUDE.md**:
   - [ ] Documentar arquitectura multi-tenant
   - [ ] Reglas de uso de EmpresaFilterMixin
   - [ ] Ejemplos de formfield_for_foreignkey
   - [ ] Flujos de usuario documentados

2. **Crear MULTI_TENANT_GUIDE.md**:
   - [ ] Guía para desarrolladores
   - [ ] Cómo agregar empresa a nuevos modelos
   - [ ] Patrones de código multi-tenant
   - [ ] Troubleshooting común

3. **Actualizar README.md**:
   - [ ] Sección de multi-tenancy
   - [ ] Screenshots del selector de empresa
   - [ ] Instrucciones de uso

4. **Testing en Producción**:
   - [ ] Crear backup de BD producción
   - [ ] Aplicar migraciones en MySQL
   - [ ] Probar con datos reales
   - [ ] Rollback plan documentado

5. **Deploy a Producción**:
   ```bash
   # En servidor
   cd ~/minerp
   git checkout multi-tenant-new
   git pull origin multi-tenant-new
   bash deploy.sh
   ```

**Estimación**: 2-3 horas

---

## CRONOGRAMA ESTIMADO

| Fase | Descripción | Estimación | Acumulado |
|------|-------------|------------|-----------|
| ✅ FASE 1 | Infraestructura Base | 1h | 1h |
| ✅ FASE 2 | Templates | 1h | 2h |
| 📋 FASE 3 | Migrar Finanzas (13 modelos) | 2-3h | 4-5h |
| 📋 FASE 4 | Migrar Monetario (3-5 modelos) | 1-2h | 5-7h |
| 📋 FASE 5 | Migrar Operación Minera (12 modelos) | 3-4h | 8-11h |
| 📋 FASE 6 | Testing Integral | 2-3h | 10-14h |
| 📋 FASE 7 | Optimizaciones UX | 2-3h | 12-17h |
| 📋 FASE 8 | Documentación y Deploy | 2-3h | 14-20h |

**Estimación total**: 14-20 horas de trabajo

---

## CHECKLIST FINAL ANTES DE MERGE

Antes de hacer merge a `main`, verificar:

- [ ] Todas las migraciones aplicadas correctamente
- [ ] Todos los modelos tienen campo `empresa`
- [ ] Todos los admins usan `EmpresaFilterMixin`
- [ ] Todos los FKs filtran por empresa
- [ ] Todas las vistas filtran por empresa
- [ ] Tests manuales completados
- [ ] Dashboard funciona correctamente
- [ ] Reportes PDF filtran por empresa
- [ ] APIs JSON filtran por empresa
- [ ] Documentación actualizada
- [ ] Deploy en producción exitoso
- [ ] Rollback plan documentado
- [ ] Backup de BD producción creado

---

## NOTAS IMPORTANTES

### Arquitectura del Sistema Multi-Tenant

**Flujo de Request**:
```
Usuario hace login
    ↓
AuthenticationMiddleware autentica
    ↓
EmpresaMiddleware inyecta request.empresa_actual desde sesión
    ↓
View usa EmpresaFilterMixin
    ↓
get_queryset() filtra por request.empresa_actual
    ↓
save_model() asigna obj.empresa = request.empresa_actual
    ↓
formfield_for_foreignkey() filtra FKs por empresa
```

**Componentes Clave**:

1. **EmpresaMiddleware** (`apps/core/middleware.py`):
   - Lee `empresa_id` de `request.session`
   - Valida acceso del usuario a la empresa
   - Inyecta `request.empresa_actual` y `request.es_superuser`

2. **EmpresaFilterMixin** (`apps/core/mixins.py`):
   - `get_queryset()`: Filtra por empresa (superuser ve todo)
   - `save_model()`: Asigna empresa en creación
   - `formfield_for_foreignkey()`: Debe sobrescribirse por cada admin
   - `formfield_for_manytomany()`: Filtra M2M por empresa
   - `get_form()`: Excluye campo empresa del form
   - `has_view_permission()`: Valida acceso
   - `has_change_permission()`: Valida acceso

3. **Context Processor** (`apps/core/context_processors.py`):
   - `empresa_activa`: Empresa actual del request
   - `empresas_disponibles`: Lista de empresas del usuario

### Reglas Críticas de Implementación

**SIEMPRE**:
- ✅ Usar `EmpresaFilterMixin` en TODOS los ModelAdmin
- ✅ Sobrescribir `formfield_for_foreignkey()` para filtrar FKs
- ✅ Probar save_model() con diferentes usuarios
- ✅ Validar que superadmin puede ver todas las empresas
- ✅ Verificar que usuario regular solo ve su(s) empresa(s)

**NUNCA**:
- ❌ Hardcodear empresa_id en queries
- ❌ Filtrar por `request.user` en lugar de `request.empresa_actual`
- ❌ Permitir acceso a datos de otras empresas
- ❌ Crear registros sin empresa asignada
- ❌ Modificar empresa de registros existentes (excepto superadmin)

### Patrón de Migración (3 pasos)

**SIEMPRE seguir este patrón** para evitar errores de integridad:

```python
# Migración 1: Agregar campo nullable
class Migration(migrations.Migration):
    operations = [
        migrations.AddField(
            model_name='modelo',
            name='empresa',
            field=models.ForeignKey(
                to='core.empresa',
                on_delete=models.PROTECT,
                null=True,
                blank=True
            ),
        ),
    ]

# Migración 2: Poblar con empresa default
class Migration(migrations.Migration):
    dependencies = [
        ('app', 'XXXX_anterior'),
    ]

    def poblar_empresa(apps, schema_editor):
        Modelo = apps.get_model('app', 'Modelo')
        Empresa = apps.get_model('core', 'Empresa')
        empresa_default = Empresa.objects.first()

        if empresa_default:
            Modelo.objects.filter(empresa__isnull=True).update(
                empresa=empresa_default
            )

    operations = [
        migrations.RunPython(poblar_empresa),
    ]

# Migración 3: Hacer NOT NULL
class Migration(migrations.Migration):
    dependencies = [
        ('app', 'XXXX_anterior'),
    ]

    operations = [
        migrations.AlterField(
            model_name='modelo',
            name='empresa',
            field=models.ForeignKey(
                to='core.empresa',
                on_delete=models.PROTECT,
                null=False,  # Ahora obligatorio
                blank=False
            ),
        ),
    ]
```

---

## COMANDOS ÚTILES

```bash
# Crear migraciones
python manage.py makemigrations [app] --skip-checks

# Aplicar migraciones
python manage.py migrate [app] --skip-checks

# Ver SQL de migración
python manage.py sqlmigrate [app] [migration_number]

# Revertir migración
python manage.py migrate [app] [migration_number]

# Shell para testing
python manage.py shell

# Crear superusuario
python manage.py createsuperuser

# Limpiar cache
find . -name "*.pyc" -delete
find . -name "__pycache__" -delete

# Commits
git add .
git commit -m "Feat: [descripción]"
git push origin multi-tenant-new

# Merge a main (al final)
git checkout main
git merge multi-tenant-new
git push origin main
```

---

## CONTACTO Y SOPORTE

**Desarrollador**: José María Núñez
**Proyecto**: MinERP - Sistema ERP Minero
**Cliente**: Demo Mining Corp S.A.C.

**Archivos de referencia**:
- `CLAUDE.md` - Instrucciones generales del proyecto
- `MULTI_TENANT_ROADMAP.md` - Este archivo (roadmap)
- `docs/` - Documentación adicional

---

**Última actualización**: 06-11-2025
**Próximo paso**: FASE 3 - Migrar Módulo Finanzas (13 modelos)
