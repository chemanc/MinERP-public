# Plan de Deployment Multi-Tenant a Producción

**Fecha Actualización**: 27-01-2025
**Branch**: `multi-tenant-new`
**Tipo**: Deployment CRÍTICO (requiere datos previos)

---

## ⚠️ ADVERTENCIA IMPORTANTE

Este deployment es **DIFERENTE** a deployments normales porque:

1. **Requiere datos iniciales en `Empresa`** antes de aplicar migraciones
2. Las migraciones agregan `empresa_id NOT NULL` a 39 modelos existentes
3. Si no hay empresas en producción, las migraciones **FALLARÁN**
4. Incluye scripts automatizados para facilitar el proceso

---

## 🎯 Estrategia de Deployment

### Opción A: Nueva Instalación (Empresa DEMO)
Para nuevas instalaciones o clientes que aún no tienen datos:
- Se crea empresa **"MinERP Demo"** con datos de ejemplo
- Permite explorar el sistema antes de configurar datos reales
- Se elimina automáticamente al crear la primera empresa real

### Opción B: Migrar Empresa Existente
Para el cliente actual (Demo Mining Corp) con datos en producción:
- Migra empresa existente al sistema multi-tenant
- Preserva todos los datos actuales
- Agrega campo `empresa_id` a registros existentes

---

## 📋 Scripts Automatizados Incluidos

| Script | Propósito | Cuándo Usar |
|--------|-----------|-------------|
| `pre_deploy_check.py` | Verificar pre-requisitos antes de deployment | **SIEMPRE antes de deploy** |
| `setup_empresa.py` | Crear/migrar empresa (FASE 1) | ANTES de deploy.sh |
| `poblar_empresa_demo.py` | Poblar empresa DEMO con datos de ejemplo | Solo para instalaciones nuevas |
| `verificar_multitenant.py` | Verificar integridad post-deployment | DESPUÉS de deploy.sh |
| `deploy.sh` | Deployment automático estándar | FASE 2 (después de FASE 1) |

---

## 🚀 Proceso Completo de Deployment

### **PRE-DEPLOYMENT**: Verificación de Pre-requisitos

```bash
cd ~/minerp

# Activar entorno virtual
source ~/virtualenv/__apps__/minerp/3.11/bin/activate

# Ejecutar verificación
python pre_deploy_check.py --production
```

**Este script verifica**:
- ✓ Tabla `core_empresa` existe
- ✓ Al menos 1 empresa existe
- ✓ Superadmins tienen `AccesoEmpresa`
- ✓ Migraciones de core aplicadas
- ✓ Git en rama correcta
- ✓ No hay cambios sin commitear
- ✓ backup.sh configurado

Si **TODOS los checks pasan**, continúa con FASE 1. Si alguno **FALLA**, corrige primero.

---

### **FASE 1**: Preparar Datos de Empresa

#### Opción A: Migrar Empresa Existente "Demo Mining Corp"

```bash
cd ~/minerp
source ~/virtualenv/__apps__/minerp/3.11/bin/activate

# Migrar empresa existente
python setup_empresa.py --migrate --production
```

**El script hace AUTOMÁTICAMENTE**:
1. **Aplica migraciones de core** si no están aplicadas (¡NUEVO!)
2. Busca empresa existente "Demo Mining Corp"
3. Si no existe, solicita datos (nombre, RUC, color)
4. Crea empresa con `es_demo=False`
5. Asigna `AccesoEmpresa` a todos los superadmins
6. Muestra resumen final

⚡ **IMPORTANTE**: No necesitas aplicar migraciones de core manualmente. El script lo hace automáticamente.

**Datos solicitados**:
- Nombre comercial (default: Demo Mining Corp)
- Razón social (default: Demo Mining Corp S.A.C.)
- RUC (default: 20000000001) ← **AJUSTAR CON RUC REAL**
- Color principal (default: #a855f7)

---

#### Opción B: Crear Empresa DEMO (Nuevas Instalaciones)

```bash
cd ~/minerp
source ~/virtualenv/__apps__/minerp/3.11/bin/activate

# Crear empresa DEMO
python setup_empresa.py --demo --production

# Poblar con datos de ejemplo (opcional pero recomendado)
python poblar_empresa_demo.py --production
```

**Empresa DEMO incluye**:
- Nombre: "MinERP Demo"
- RUC: 00000000001 (especial para identificar DEMO)
- Color: #6366f1 (azul indigo)
- Flag: `es_demo=True`

**Datos de ejemplo** (si se ejecuta `poblar_empresa_demo.py`):
- 5 trabajadores (3 cargos diferentes)
- 3 socios con participaciones
- 2 monedas (PEN, USD) con tipo de cambio
- 1 labor, 1 veta, 1 frente
- 1 cuadrilla completa (4 integrantes)

**Comportamiento especial**:
- Al crear la **primera empresa real**, la empresa DEMO se **elimina automáticamente**
- Todos los datos DEMO se eliminan (CASCADE)
- Permite a nuevos clientes explorar antes de configurar

---

### **FASE 2**: Ejecutar Deployment Estándar

Una vez completada FASE 1 (empresa creada y accesos configurados):

```bash
cd ~/minerp

# Deployment automático
bash deploy.sh
```

**El script automáticamente**:
1. ✅ Actualiza código desde Git (rama `multi-tenant-new`)
2. ✅ Preserva archivos con credenciales (.env, backup.sh, passenger_wsgi.py)
3. ✅ Instala/actualiza dependencias
4. ✅ Aplica migraciones (incluyendo 3 nuevas con `empresa_id`)
5. ✅ Recolecta archivos estáticos
6. ✅ Reinicia la aplicación (Passenger)

**Migraciones aplicadas**:
- `core.0003`: Agrega campo `es_demo` a modelo Empresa
- `finanzas.0004`: Agrega `empresa_id` a 17 modelos de Finanzas
- `monetario.0007`: Agrega `empresa_id` a 5 modelos de Monetario
- `operacion_minera.0006`: Agrega `empresa_id` a 12 modelos de Operación Minera

**Total**: 39 modelos con soporte multi-tenant

---

## 🔍 Verificación Post-Deployment

### 1. Ejecutar Verificación de Integridad

```bash
python verificar_multitenant.py
```

**Resultado esperado**: Exit code 0 (sin errores)

---

### 2. Probar en Navegador

1. Abrir: https://your-domain.com/admin/
2. Login con superadmin
3. Verificar flujo completo de checkout y filtrado

---

## 🐛 Troubleshooting

Ver documentación completa para soluciones a errores comunes.

---

## 📝 Checklist de Deployment

**ANTES**:
- [ ] `python pre_deploy_check.py --production` ✓

**FASE 1**:
- [ ] `python setup_empresa.py --migrate --production`

**FASE 2**:
- [ ] `bash deploy.sh`

**DESPUÉS**:
- [ ] `python verificar_multitenant.py` ✓

---

**Desarrollado por**: José María Núñez
**Última actualización**: 27-01-2025
