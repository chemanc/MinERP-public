# Plan de Testing Multi-Tenant - MinERP

**Fecha**: 07-01-2025
**Branch**: `multi-tenant-new`
**Estado**: ✅ **BUG CRÍTICO CORREGIDO** - Listo para testing completo

---

## 🐛 Bug Corregido

### Problema Diagnosticado
```
sqlite3.IntegrityError: NOT NULL constraint failed: personal_cargo.empresa_id
```

**Causa raíz**: Django validaba el formulario ANTES de ejecutar `save_model()`. Como el campo `empresa` estaba excluido del formulario pero es `NOT NULL` en la base de datos, la validación fallaba.

**Solución implementada**:
- Agregado `save_form()` en `EmpresaFilterMixin` que se ejecuta ANTES de la validación
- `save_form()` asigna `obj.empresa = request.empresa_actual` automáticamente
- `save_model()` ahora solo valida y muestra error si no hay empresa seleccionada

**Commit**: `1150ff7` - "Fix: Corregir asignación automática de empresa en EmpresaFilterMixin"

---

## 📋 Plan de Testing Completo

### Pre-requisitos
1. **Servidor corriendo**: `python manage.py runserver`
2. **Base de datos actualizada**: Migraciones aplicadas
3. **Datos de prueba**: 2 empresas creadas con datos diferentes
4. **Usuarios de prueba**:
   - Superadmin (is_superuser=True)
   - Usuario normal con acceso a Empresa 1
   - Usuario normal con acceso a Empresa 2
   - Usuario normal con acceso a ambas empresas

---

## TEST 1: Superadmin - Modo "TODAS LAS EMPRESAS"

### Pasos:
1. Login como superadmin
2. Ir a `/seleccionar-empresa/`
3. Seleccionar "TODAS LAS EMPRESAS"
4. Click "Continuar"

### Resultados Esperados:
- ✅ Redirige a `/admin/`
- ✅ Header muestra: "Todas" con icono `domain`
- ✅ Botón "Cambiar" visible
- ✅ Ir a `/admin/personal/cargo/`
- ✅ Lista muestra cargos de **AMBAS** empresas
- ✅ Columna "Empresa" muestra nombre de cada empresa

### Crear Nuevo Registro en Modo "Todas":
1. Click "Agregar Cargo"
2. Llenar formulario (nombre, nivel, etc.)
3. **NO debe aparecer campo "Empresa" en el formulario**
4. Click "Guardar"

**Resultado Esperado**:
- ❌ NO debe guardar
- ✅ Debe mostrar mensaje de error:
  ```
  Debe seleccionar una empresa específica en el selector de empresas (navbar)
  para crear nuevos registros. No puede crear registros en modo "Todas las empresas".
  ```

---

## TEST 2: Superadmin - Empresa Específica (Empresa 1)

### Pasos:
1. Estando en modo "Todas", click en botón "Cambiar"
2. Seleccionar "Empresa 1"
3. Click "Continuar"

### Resultados Esperados:
- ✅ Redirige a `/admin/`
- ✅ Header muestra: Badge morado + "Nombre Empresa 1"
- ✅ Ir a `/admin/personal/cargo/`
- ✅ Lista muestra **SOLO** cargos de Empresa 1
- ✅ Columna "Empresa" muestra "Empresa 1" en todos los registros

### Crear Nuevo Registro en Empresa 1:
1. Click "Agregar Cargo"
2. Llenar formulario:
   - Nombre: "Cargo Test E1"
   - Nivel: Operario
   - Activo: Sí
3. Click "Guardar"

**Resultado Esperado**:
- ✅ Debe guardar correctamente
- ✅ Redirige a lista de cargos
- ✅ El nuevo cargo aparece en la lista
- ✅ Columna "Empresa" muestra "Empresa 1"

### Verificar Asignación Automática:
1. Entrar al cargo recién creado (click en nombre)
2. **Campo "Empresa" NO debe ser editable** (debe estar en readonly o excluido)
3. En el panel de Auditoría, debe mostrar "Empresa 1"

---

## TEST 3: Superadmin - Cambiar a Empresa 2

### Pasos:
1. Click en botón "Cambiar"
2. Seleccionar "Empresa 2"
3. Click "Continuar"

### Resultados Esperados:
- ✅ Header muestra: Badge morado + "Nombre Empresa 2"
- ✅ Ir a `/admin/personal/cargo/`
- ✅ Lista muestra **SOLO** cargos de Empresa 2
- ✅ El cargo "Cargo Test E1" NO aparece (es de Empresa 1)

### Crear Nuevo Registro en Empresa 2:
1. Click "Agregar Cargo"
2. Llenar formulario: "Cargo Test E2"
3. Click "Guardar"

**Resultado Esperado**:
- ✅ Debe guardar correctamente
- ✅ Columna "Empresa" muestra "Empresa 2"

### Volver a Empresa 1:
1. Click "Cambiar" → Seleccionar "Empresa 1"
2. Ir a `/admin/personal/cargo/`

**Resultado Esperado**:
- ✅ "Cargo Test E1" SÍ aparece
- ✅ "Cargo Test E2" NO aparece

---

## TEST 4: Usuario Normal - 1 Empresa Asignada

### Pre-requisito:
- Crear usuario "usuario1" (no superuser)
- Crear `AccesoEmpresa` para usuario1 → Empresa 1 (activo=True)

### Pasos:
1. Logout de superadmin
2. Login como "usuario1"

### Resultados Esperados:
- ✅ **AUTO-CHECKOUT**: Debe redirigir directamente a `/admin/` (sin pasar por selector)
- ✅ Header muestra: Badge + "Nombre Empresa 1"
- ✅ Botón "Cambiar" **NO debe aparecer** (solo tiene 1 empresa)
- ✅ Ir a `/admin/personal/cargo/`
- ✅ Lista muestra **SOLO** cargos de Empresa 1
- ✅ **NO debe ver** filtro de "Empresa" en list_filter (solo tiene una empresa)

### Crear Nuevo Registro:
1. Click "Agregar Cargo"
2. Llenar formulario: "Cargo Usuario1"
3. Click "Guardar"

**Resultado Esperado**:
- ✅ Debe guardar correctamente
- ✅ Asignado automáticamente a Empresa 1

---

## TEST 5: Usuario Normal - Múltiples Empresas

### Pre-requisito:
- Crear usuario "usuario2" (no superuser)
- Crear `AccesoEmpresa` para usuario2 → Empresa 1 (activo=True)
- Crear `AccesoEmpresa` para usuario2 → Empresa 2 (activo=True)

### Pasos:
1. Login como "usuario2"

### Resultados Esperados:
- ✅ Redirige a `/seleccionar-empresa/` (tiene múltiples empresas)
- ✅ Selector muestra **SOLO** Empresa 1 y Empresa 2
- ✅ **NO muestra** "TODAS LAS EMPRESAS" (no es superadmin)

### Seleccionar Empresa 1:
1. Seleccionar "Empresa 1" → Click "Continuar"
2. Header muestra: Badge + "Empresa 1"
3. Botón "Cambiar" **SÍ debe aparecer** (tiene múltiples empresas)

### Cambiar a Empresa 2:
1. Click "Cambiar"
2. Seleccionar "Empresa 2" → Click "Continuar"
3. Header muestra: Badge + "Empresa 2"

---

## TEST 6: Filtrado de ForeignKeys

### Pasos (como superadmin en Empresa 1):
1. Ir a `/admin/personal/trabajador/add/`
2. Abrir dropdown de "Cargo Actual"

**Resultado Esperado**:
- ✅ Debe mostrar **SOLO** cargos de Empresa 1
- ✅ **NO debe mostrar** cargos de Empresa 2

### Cambiar a Empresa 2:
1. Click "Cambiar" → Empresa 2
2. Ir a `/admin/personal/trabajador/add/`
3. Abrir dropdown de "Cargo Actual"

**Resultado Esperado**:
- ✅ Debe mostrar **SOLO** cargos de Empresa 2

---

## TEST 7: Permisos de Edición/Eliminación

### Pasos (como usuario1 con acceso solo a Empresa 1):
1. Login como usuario1
2. Ir a `/admin/personal/cargo/`
3. Intentar acceder directamente a un cargo de Empresa 2:
   - Obtener URL: `/admin/personal/cargo/2/change/` (donde 2 es un cargo de Empresa 2)
   - Pegar URL en navegador

**Resultado Esperado**:
- ✅ Debe mostrar error 403 Forbidden o redirigir a lista
- ✅ **NO debe permitir** ver/editar cargo de otra empresa

---

## TEST 8: Testing de Todos los Modelos de Personal

### Modelos a Testear (9 totales):
1. ✅ **RegimenLaboral**: Crear en E1, verificar filtrado
2. ✅ **Cargo**: Crear en E2, verificar filtrado
3. ✅ **HistorialSueldo**: Crear para cargo de E1, no debe aparecer en E2
4. ✅ **Trabajador**: Crear en E1, verificar cargo filtrado
5. ✅ **CuentaBancaria**: Crear para trabajador de E1
6. ✅ **EventoLaboral**: Crear para trabajador de E1
7. ✅ **PeriodoPagado**: Verificar filtrado por trabajador
8. ✅ **Pago**: Verificar filtrado por periodo
9. ✅ **RegistroTrabajo**: Verificar filtrado por trabajador

---

## TEST 9: Widget del Header

### Casos a Verificar:

**Superadmin en modo "Todas"**:
```html
<div class="empresa-current-display">
  <span class="material-symbols-outlined">domain</span>
  <span class="empresa-name">Todas</span>
</div>
<a href="/cambiar-empresa/" class="empresa-change-btn">Cambiar</a>
```

**Superadmin en Empresa específica**:
```html
<div class="empresa-current-display">
  <div class="empresa-badge" style="background-color: #a855f7;"></div>
  <span class="empresa-name">Nombre Empresa</span>
</div>
<a href="/cambiar-empresa/" class="empresa-change-btn">Cambiar</a>
```

**Usuario normal con 1 empresa**:
```html
<div class="empresa-current-display">
  <div class="empresa-badge" style="background-color: #a855f7;"></div>
  <span class="empresa-name">Nombre Empresa</span>
</div>
<!-- NO debe aparecer botón "Cambiar" -->
```

---

## ✅ Checklist Final

### Funcionalidades Core:
- [ ] Middleware inyecta `request.empresa_actual` correctamente
- [ ] Context processor agrega `empresa_activa` al template
- [ ] Widget del header muestra empresa actual
- [ ] Botón "Cambiar" redirige a `/cambiar-empresa/`

### Filtrado:
- [ ] Superadmin ve todos en modo "Todas"
- [ ] Superadmin ve solo su empresa seleccionada
- [ ] Usuario normal solo ve su empresa
- [ ] ForeignKeys filtrados por empresa actual

### Creación de Registros:
- [ ] NO se puede crear en modo "Todas" (muestra error)
- [ ] Sí se puede crear en empresa específica
- [ ] Campo `empresa` se asigna automáticamente
- [ ] Campo `empresa` NO aparece en formulario

### Seguridad:
- [ ] Usuario NO puede ver registros de otra empresa
- [ ] Usuario NO puede editar registros de otra empresa
- [ ] Usuario NO puede eliminar registros de otra empresa
- [ ] URLs directas están protegidas

### Admin Interface:
- [ ] Columna "Empresa" en list_display (solo superadmin)
- [ ] Filtro "Empresa" en list_filter (solo superadmin)
- [ ] Usuario normal NO ve filtro de empresa
- [ ] Estados y badges funcionan correctamente

---

## 🚀 Servidor de Testing

**Comando**:
```bash
python manage.py runserver
```

**URL**: http://127.0.0.1:8000/admin/

**Estado actual**: ✅ Servidor corriendo correctamente

---

## 📊 Resultados del Testing

Una vez completado el testing, reportar:

### Casos de Éxito (✅):
- [Listar aquí]

### Casos con Problemas (❌):
- [Listar aquí]

### Bugs Encontrados (🐛):
- [Listar aquí]

---

**Notas**:
- El bug crítico de `NOT NULL constraint` ha sido corregido
- Todos los modelos de Personal tienen el campo `empresa` agregado
- El sistema está listo para testing exhaustivo
