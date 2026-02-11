# Documentación MinERP

Documentación completa del proyecto MinERP - Sistema ERP Minero Multi-Tenant.

---

## 📚 Índice de Documentación

### 🚀 Deployment y Producción

| Documento | Descripción | Cuándo Usarlo |
|-----------|-------------|---------------|
| [DEPLOYMENT.md](DEPLOYMENT.md) | Guía general de deployment a producción | Deployments estándar (no multi-tenant) |
| [DEPLOYMENT_MULTI_TENANT.md](DEPLOYMENT_MULTI_TENANT.md) | ⚠️ **Guía especial deployment multi-tenant** | **USAR PARA PRÓXIMO DEPLOYMENT** |
| [DEPLOY_STATIC_FILES.md](DEPLOY_STATIC_FILES.md) | Solución de problemas con archivos estáticos | Si los estilos no cargan en producción |
| [README_DEPLOYMENT.md](README_DEPLOYMENT.md) | README rápido de deployment | Referencia rápida de comandos |
| [BACKUP_SETUP.md](BACKUP_SETUP.md) | Configuración de backups automáticos | Setup inicial de backups en servidor |

### 🗺️ Roadmaps y Planes

| Documento | Descripción | Estado |
|-----------|-------------|--------|
| [MULTI_TENANT_ROADMAP.md](MULTI_TENANT_ROADMAP.md) | Roadmap completo implementación multi-tenant | ✅ **COMPLETADO** |
| [ROADMAP_OPERACION_MINERA.md](ROADMAP_OPERACION_MINERA.md) | Roadmap módulo Operación Minera | ✅ Completado (9 fases) |

### 🧪 Testing y Verificación

| Documento | Descripción | Uso |
|-----------|-------------|-----|
| [TEST_MULTI_TENANT.md](TEST_MULTI_TENANT.md) | Plan de testing completo multi-tenant | Testing manual antes de deployment |
| [TEST_CHECKOUT.md](TEST_CHECKOUT.md) | Guía de testing flujo de checkout | Verificar sistema de empresas |

### 🔧 Referencia y Seguridad

| Documento | Descripción | Uso |
|-----------|-------------|-----|
| [QUICK_REFERENCE.md](QUICK_REFERENCE.md) | Referencia rápida de comandos | Consulta diaria |
| [SECURITY_CHECKLIST.md](SECURITY_CHECKLIST.md) | Checklist de seguridad | Antes de cada deployment |

---

## 🎯 Guías Recomendadas Según Caso

### Caso 1: Primer Deployment a Producción
1. Leer: [DEPLOYMENT.md](DEPLOYMENT.md)
2. Revisar: [SECURITY_CHECKLIST.md](SECURITY_CHECKLIST.md)
3. Configurar: [BACKUP_SETUP.md](BACKUP_SETUP.md)
4. Ejecutar: `bash deploy.sh`

### Caso 2: Deployment Multi-Tenant (PRÓXIMO)
1. ⚠️ **IMPORTANTE**: Leer [DEPLOYMENT_MULTI_TENANT.md](DEPLOYMENT_MULTI_TENANT.md)
2. Crear empresa ANTES de deployment (FASE 1)
3. Ejecutar: `bash deploy.sh` (FASE 2)
4. Verificar: `python verificar_multitenant.py`
5. Testing: Seguir [TEST_MULTI_TENANT.md](TEST_MULTI_TENANT.md)

### Caso 3: Los Estilos No Cargan
1. Leer: [DEPLOY_STATIC_FILES.md](DEPLOY_STATIC_FILES.md)
2. Ejecutar: `python manage.py collectstatic`
3. Verificar: `.htaccess` con reglas de reescritura

### Caso 4: Deployment Rápido (Ya Configurado)
1. `cd ~/minerp`
2. `bash deploy.sh`
3. Verificar: https://your-domain.com/admin/

---

## 📖 Documentación Principal del Proyecto

Para información general del proyecto, arquitectura y reglas de desarrollo:
- Ver archivo [CLAUDE.md](../CLAUDE.md) en la raíz del proyecto

---

## 🔄 Estado Actual del Proyecto

**Versión**: 1.0
**Ambiente**: Producción (https://your-domain.com)
**Branch Activo**: `multi-tenant-new` (pendiente de merge a `main`)
**Última Actualización**: 07-11-2025

### Módulos Implementados
- ✅ Autenticación y Permisos (100%)
- ✅ Personal (100%)
- ✅ Finanzas (100%)
- ✅ Sistema Monetario (100%)
- ✅ Operación Minera (100% - 9 fases)
- ✅ **Multi-Tenant (100% - listo para deployment)** 🆕

### Próximos Módulos
- 📋 Almacén
- 📋 Inventario

---

**Desarrollado por**: José María Núñez
**Cliente**: Demo Mining Corp S.A.C.
**Framework**: Django 5.2+ | Python 3.11+
