# Guía de Testing - Sistema de Checkout Multi-Tenant

**Fecha**: 06-11-2025
**Branch**: `multi-tenant-new`
**Servidor**: http://127.0.0.1:8000

---

## 🎯 Objetivo del Testing

Verificar que el **FLUJO DE CHECKOUT** funciona correctamente según las especificaciones:
- TODO gira alrededor del checkout de empresa
- La empresa seleccionada determina TODOS los registros en BD
- Superadmin tiene opción "TODAS LAS EMPRESAS"
- Usuarios normales: checkout automático (1 empresa) o manual (múltiples)

---

## ✅ CHECKLIST DE PRUEBAS

### 1. Landing Page
- [ ] Abrir http://127.0.0.1:8000/
- [ ] Verificar que se ve la landing page con 6 beneficios
- [ ] Hacer clic en "Ir al Panel de Administración"
- [ ] Debe redirigir a `/admin/login/`

---

### 2. Login y Checkout - SUPERADMIN

**Usuario**: `admin` (superuser)

#### 2.1 Login
- [ ] Ingresar en `/admin/login/`
- [ ] Usar credenciales de superadmin
- [ ] Hacer clic en "Iniciar sesión"

#### 2.2 Redirección a Selector de Empresa (CHECKOUT)
- [ ] **VERIFICAR**: Debe redirigir a `/seleccionar-empresa/` (NO directo al dashboard)
- [ ] **VERIFICAR**: Debe mostrar título "✓ Checkout - Seleccionar Empresa"
- [ ] **VERIFICAR**: Debe mostrar opción especial "🌐 TODAS LAS EMPRESAS" con gradiente purple
- [ ] **VERIFICAR**: Debe listar todas las empresas activas del sistema
- [ ] **VERIFICAR**: Si hay >10 empresas, debe mostrar buscador

#### 2.3 Checkout en "TODAS LAS EMPRESAS"
- [ ] Hacer clic en "🌐 TODAS LAS EMPRESAS"
- [ ] **VERIFICAR**: Mensaje "✓ Checkout: Todas las empresas (Modo Superadmin)"
- [ ] **VERIFICAR**: Redirige a `/admin/` (dashboard)
- [ ] **VERIFICAR**: En el header debe aparecer empresa actual o "Todas"
- [ ] **VERIFICAR**: En listados de modelos, debe ver TODAS las empresas

#### 2.4 Checkout en Empresa Específica
- [ ] Hacer clic en el botón/widget de empresa en el header (si existe)
- [ ] O navegar manualmente a `/cambiar-empresa/`
- [ ] Seleccionar una empresa específica (ej: "Empresa 1")
- [ ] **VERIFICAR**: Mensaje "✓ Checkout exitoso: Empresa 1"
- [ ] **VERIFICAR**: Redirige a `/admin/`
- [ ] **VERIFICAR**: En listados solo debe ver datos de esa empresa

---

### 3. Login y Checkout - USUARIO CON 1 EMPRESA

**Usuario**: Crear usuario de prueba con acceso a 1 sola empresa

#### 3.1 Login
- [ ] Ingresar en `/admin/login/`
- [ ] Usar credenciales del usuario

#### 3.2 Auto-Checkout
- [ ] **VERIFICAR**: NO debe mostrar selector
- [ ] **VERIFICAR**: Debe hacer checkout automático
- [ ] **VERIFICAR**: Mensaje "✓ Checkout automático: [Nombre Empresa]"
- [ ] **VERIFICAR**: Redirige directo a `/admin/` (dashboard)
- [ ] **VERIFICAR**: Solo ve datos de SU empresa

#### 3.3 Intentar Acceder a Otra Empresa
- [ ] Navegar manualmente a `/seleccionar-empresa/`
- [ ] **VERIFICAR**: Solo debe ver su empresa asignada
- [ ] **VERIFICAR**: NO debe ver opción "TODAS LAS EMPRESAS"

---

### 4. Login y Checkout - USUARIO CON MÚLTIPLES EMPRESAS

**Usuario**: Crear usuario de prueba con acceso a 2+ empresas

#### 4.1 Login
- [ ] Ingresar en `/admin/login/`
- [ ] Usar credenciales del usuario

#### 4.2 Selector Manual de Checkout
- [ ] **VERIFICAR**: Debe redirigir a `/seleccionar-empresa/`
- [ ] **VERIFICAR**: Debe mostrar solo las empresas asignadas
- [ ] **VERIFICAR**: NO debe ver "TODAS LAS EMPRESAS"
- [ ] **VERIFICAR**: Si tiene >10 empresas, debe ver buscador

#### 4.3 Checkout en Empresa Específica
- [ ] Hacer clic en una empresa (ej: "Empresa 1")
- [ ] **VERIFICAR**: Mensaje "✓ Checkout exitoso: Empresa 1"
- [ ] **VERIFICAR**: Redirige a `/admin/`
- [ ] **VERIFICAR**: Solo ve datos de esa empresa

#### 4.4 Cambiar de Empresa
- [ ] Hacer clic en botón de cambiar empresa (header/navbar)
- [ ] O navegar a `/cambiar-empresa/`
- [ ] **VERIFICAR**: Redirige a `/seleccionar-empresa/`
- [ ] Seleccionar otra empresa (ej: "Empresa 2")
- [ ] **VERIFICAR**: Cambió el checkout correctamente
- [ ] **VERIFICAR**: Ahora solo ve datos de "Empresa 2"

---

### 5. Login y Checkout - USUARIO SIN EMPRESAS

**Usuario**: Crear usuario SIN ningún AccesoEmpresa

#### 5.1 Login
- [ ] Ingresar en `/admin/login/`
- [ ] Usar credenciales del usuario

#### 5.2 Página de Error
- [ ] **VERIFICAR**: Debe mostrar template `sin_empresas.html`
- [ ] **VERIFICAR**: Muestra mensaje de error
- [ ] **VERIFICAR**: Muestra usuario actual
- [ ] **VERIFICAR**: Botón "Cerrar Sesión" funciona

---

### 6. Middleware y Redirecciones

#### 6.1 Acceso sin Checkout
- [ ] Hacer login como cualquier usuario
- [ ] Borrar manualmente `empresa_id` de la sesión (en navegador o shell)
- [ ] Intentar acceder a `/admin/personal/cargo/`
- [ ] **VERIFICAR**: Debe redirigir a `/seleccionar-empresa/`

#### 6.2 Checkout Persistente
- [ ] Hacer checkout en una empresa
- [ ] Navegar por diferentes módulos del admin
- [ ] Refrescar la página (F5)
- [ ] **VERIFICAR**: El checkout se mantiene (no pide seleccionar otra vez)

#### 6.3 Logout Limpia Checkout
- [ ] Hacer checkout en una empresa
- [ ] Hacer logout
- [ ] Volver a hacer login
- [ ] **VERIFICAR**: Debe pedir checkout nuevamente (NO recuerda la empresa anterior)

---

### 7. Creación de Registros (CRÍTICO)

#### 7.1 Superadmin en Modo "TODAS"
- [ ] Login como superadmin
- [ ] Checkout en "TODAS LAS EMPRESAS"
- [ ] Intentar crear un Cargo nuevo en `/admin/personal/cargo/add/`
- [ ] **VERIFICAR**: Debe mostrar error (no puede crear sin empresa específica)
- [ ] Cambiar checkout a empresa específica
- [ ] Crear Cargo nuevamente
- [ ] **VERIFICAR**: Se crea correctamente con `empresa = empresa_actual`

#### 7.2 Usuario Normal
- [ ] Login como usuario normal (con 1 o múltiples empresas)
- [ ] Checkout en su empresa
- [ ] Crear un Cargo nuevo
- [ ] **VERIFICAR**: Se crea con `empresa = empresa_actual` automáticamente
- [ ] **VERIFICAR**: El campo `empresa` NO aparece en el formulario
- [ ] **VERIFICAR**: En la BD, el registro tiene `empresa_id` correcto

---

### 8. Filtrado de Querysets

#### 8.1 Superadmin en "TODAS"
- [ ] Login como superadmin
- [ ] Checkout en "TODAS LAS EMPRESAS"
- [ ] Ir a `/admin/personal/cargo/`
- [ ] **VERIFICAR**: Debe ver cargos de TODAS las empresas
- [ ] **VERIFICAR**: Columna "Empresa" debe mostrar diferentes empresas

#### 8.2 Superadmin en Empresa Específica
- [ ] Cambiar checkout a "Empresa 1"
- [ ] Ir a `/admin/personal/cargo/`
- [ ] **VERIFICAR**: Solo debe ver cargos de "Empresa 1"

#### 8.3 Usuario Normal
- [ ] Login como usuario normal
- [ ] Checkout en su empresa
- [ ] Ir a `/admin/personal/cargo/`
- [ ] **VERIFICAR**: Solo ve cargos de SU empresa
- [ ] **VERIFICAR**: NO puede ver/acceder a datos de otras empresas

---

### 9. Buscador de Empresas (Si >10 empresas)

#### 9.1 Crear Empresas de Prueba
- [ ] Como superadmin, crear 15 empresas en total
- [ ] Logout y login nuevamente

#### 9.2 Verificar Buscador
- [ ] En `/seleccionar-empresa/`
- [ ] **VERIFICAR**: Debe aparecer input de búsqueda "🔍 Buscar empresa..."
- [ ] Escribir parte del nombre de una empresa
- [ ] **VERIFICAR**: Filtrado en tiempo real funciona
- [ ] **VERIFICAR**: Solo muestra empresas que coinciden con la búsqueda

---

### 10. Seguridad y Validaciones

#### 10.1 Acceso No Autorizado
- [ ] Login como usuario con acceso solo a "Empresa 1"
- [ ] Intentar acceder manualmente a datos de "Empresa 2" (modificando URL)
- [ ] **VERIFICAR**: Debe bloquear el acceso (403 o redirect)

#### 10.2 Empresa Desactivada
- [ ] Como superadmin, desactivar una empresa (`activa=False`)
- [ ] Login como usuario que tenía acceso a esa empresa
- [ ] **VERIFICAR**: NO debe aparecer en el selector
- [ ] **VERIFICAR**: Si tenía checkout en esa empresa, debe pedir nuevo checkout

---

## 🐛 PROBLEMAS CONOCIDOS (Si los encuentras)

### Widget de Empresa en Header
- **Estado**: Pendiente de rediseño
- **Síntoma**: Widget tiene lógica antigua con `?empresa_id=`
- **Workaround**: Usar `/cambiar-empresa/` manualmente

### Branding "MinERP - Administración"
- **Estado**: Desapareció en algún momento
- **Síntoma**: No se ve el título del sitio
- **Pendiente**: Recuperar en próxima sesión

### Sidebar sin Filtrar
- **Estado**: Usuarios normales ven "Empresas" y "Usuarios"
- **Síntoma**: Deberían ver solo lo que tienen permisos
- **Pendiente**: Filtrar sidebar según permisos

---

## 📊 RESULTADOS ESPERADOS

Al finalizar todas las pruebas:

✅ **Flujo de checkout funciona al 100%**
✅ **Redirecciones automáticas correctas**
✅ **Mensajes informativos claros**
✅ **Filtrado por empresa funciona**
✅ **Creación de registros asigna empresa correcta**
✅ **Seguridad: usuarios solo ven SUS empresas**
✅ **Superadmin tiene control total**

---

## 🚀 PRÓXIMOS PASOS (Después del testing)

1. Rediseñar widget de empresa en header
2. Recuperar branding "MinERP - Administración"
3. Filtrar sidebar (Empresas/Usuarios solo para superadmin)
4. Aplicar EmpresaFilterMixin a todos los admins de Personal
5. Implementar formfield_for_foreignkey para filtrar FKs
6. FASE 3: Migrar Finanzas (13 modelos)
7. FASE 4: Migrar Monetario
8. FASE 5: Migrar Operación Minera

---

**Desarrollador**: José María Núñez
**Cliente**: Demo Mining Corp S.A.C.
**Proyecto**: MinERP - Sistema ERP Minero Multi-Tenant
