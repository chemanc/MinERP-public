# MinERP - Sistema ERP para Minería

Sistema ERP desarrollado a medida para la gestión integral de operaciones mineras.

**Estado**: ✅ Production-ready

---

## 🚀 Inicio Rápido

### Desarrollo Local

```bash
# 1. Clonar repositorio
git clone <repo-url>
cd minERP

# 2. Crear entorno virtual
python -m venv venv_minerp
source venv_minerp/bin/activate  # Linux/Mac
venv_minerp\Scripts\activate     # Windows

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar variables de entorno
cp .env.example .env
# Editar .env con tus credenciales

# 5. Aplicar migraciones
python manage.py migrate

# 6. Crear superusuario
python manage.py createsuperuser

# 7. Ejecutar servidor
python manage.py runserver
```

Acceder a: http://127.0.0.1:8000/admin/

---

## 📂 Estructura del Proyecto

```
minerp/
├── apps/                           # Aplicaciones Django
│   ├── core/                      # Multi-Tenant (Empresa, AccesoEmpresa)
│   ├── autenticacion/             # Permisos granulares y usuarios
│   ├── personal/                  # Gestión de personal y nómina
│   ├── finanzas/                  # Finanzas, socios y participaciones
│   ├── monetario/                 # Sistema de tipos de cambio
│   └── operacion_minera/          # Operaciones mineras completas
│
├── minerp/                         # Configuración del proyecto
│   ├── settings/
│   │   ├── base.py                # Configuración base
│   │   ├── development.py         # Desarrollo
│   │   └── production.py          # Producción
│   └── urls.py
│
├── docs/                           # 📖 Documentación completa
│   ├── README.md                  # Índice de documentación
│   ├── DEPLOYMENT_MULTI_TENANT.md # ⚠️ PRÓXIMO DEPLOYMENT
│   ├── DEPLOYMENT.md              # Deployment estándar
│   ├── MULTI_TENANT_ROADMAP.md    # Roadmap multi-tenant
│   ├── ROADMAP_OPERACION_MINERA.md
│   ├── TEST_MULTI_TENANT.md       # Testing completo
│   ├── TEST_CHECKOUT.md
│   ├── SECURITY_CHECKLIST.md
│   ├── QUICK_REFERENCE.md
│   ├── DEPLOY_STATIC_FILES.md
│   └── BACKUP_SETUP.md
│
├── templates/                      # Templates personalizados
│   ├── admin/                     # Django Admin customizado
│   └── core/                      # Selector de empresa
│
├── deploy.sh                       # Script de deployment automático
├── verificar_multitenant.py        # Script de verificación integridad
├── backup.sh.example               # Plantilla para backups
├── passenger_wsgi.py.example       # Plantilla WSGI
├── requirements.txt                # Dependencias Python
├── .env.example                    # Plantilla de variables de entorno
├── .gitignore
├── CLAUDE.md                       # Contexto del proyecto para IA
└── README.md                       # Este archivo
```

---

## 📚 Documentación

### Para Desarrollo
- **[CLAUDE.md](CLAUDE.md)** - Arquitectura, reglas de negocio y convenciones del proyecto

### Para Deployment
- **[docs/README.md](docs/README.md)** - 📖 **ÍNDICE COMPLETO DE DOCUMENTACIÓN**
- **[docs/DEPLOYMENT_MULTI_TENANT.md](docs/DEPLOYMENT_MULTI_TENANT.md)** - ⚠️ **PRÓXIMO DEPLOYMENT (Multi-Tenant)**
- **[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)** - Guía general de deployment
- **[docs/QUICK_REFERENCE.md](docs/QUICK_REFERENCE.md)** - Comandos y operaciones frecuentes
- **[docs/SECURITY_CHECKLIST.md](docs/SECURITY_CHECKLIST.md)** - Checklist de seguridad

---

## 🏗️ Módulos Implementados

### ✅ Autenticación y Permisos (100%)
Sistema de permisos granulares:
- Permisos CRUD por modelo (ver, crear, editar, eliminar)
- Modo solo lectura
- Relación 1:1 Usuario ↔ Socio (opcional)
- Admin site personalizado con filtrado dinámico

### ✅ Personal (100%)
Gestión completa de trabajadores, nómina y régimen laboral minero:
- Dashboard en tiempo real con estados calculados
- Historial de sueldos (única fuente de verdad)
- Eventos laborales (jornadas extra, bonos, descuentos)
- Generación de vouchers de pago

### ✅ Finanzas (100%)
Sistema financiero y gestión de socios:
- Participaciones registrales y no registrales
- Control tributario completo
- Gestión de egresos con detección de sobreprecios
- Cuotas y multas automáticas

### ✅ Monetario (100%)
Sistema de tipos de cambio:
- Integración con APIs (DeColecta + CurrencyAPI)
- Actualización automática
- Historial completo de operaciones

### ✅ Operación Minera (100%) 🆕
Gestión completa de operaciones mineras:
- Estructura jerárquica de frentes (ilimitada recursión)
- Sistema de cuadrillas con turnos (DIA/NOCHE)
- Operaciones diarias con KPIs
- Dashboards interactivos con Chart.js
- Reportes PDF y exportación Excel
- Timeline y calendario (FullCalendar.js)
- Árbol jerárquico de frentes (JSTree)
- Sistema de alertas automáticas

### ✅ Multi-Tenant (100%) 🆕
Sistema multi-empresa:
- Selector de empresa con checkout
- Filtrado automático por empresa
- Superadmin puede ver "TODAS LAS EMPRESAS"
- Control de acceso por empresa (AccesoEmpresa)
- 39 modelos con soporte multi-tenant

### 📋 Pendientes (Fase 2)
- Almacén: Control de insumos y requerimientos
- Inventario: Gestión de activos y mantenimiento

---

## 🛠️ Stack Tecnológico

- **Backend**: Django 5.2+ | Python 3.11+
- **Base de datos**: MySQL (producción) | SQLite (desarrollo)
- **Servidor**: cPanel + Passenger WSGI
- **Admin Theme**: Django Unfold 0.68.0 (TailwindCSS, HTMX, Alpine.js)
- **Frontend**: Django Admin personalizado + Bootstrap 5
- **JavaScript**: Chart.js 4.4.0, FullCalendar.js 6.1.10, JSTree 3.3.16
- **Reportes**: ReportLab 4.2.5, django-import-export 4.3.4
- **APIs**: DeColecta, CurrencyAPI

---

## 🚀 Deployment

### ⚠️ Próximo Deployment: Multi-Tenant

El próximo deployment requiere pasos especiales. **NO usar deployment estándar**.

**IMPORTANTE**: Ver [docs/DEPLOYMENT_MULTI_TENANT.md](docs/DEPLOYMENT_MULTI_TENANT.md)

**Proceso resumido**:
1. **FASE 1**: Crear empresa en producción (ANTES de deploy)
2. **FASE 2**: Ejecutar `bash deploy.sh`
3. **Verificar**: `python verificar_multitenant.py`

---

### Deployment Estándar (después de multi-tenant)

```bash
ssh usuario@servidor
cd ~/minerp
bash deploy.sh
```

El script automáticamente:
1. ✅ Actualiza código desde Git
2. ✅ Preserva archivos con credenciales
3. ✅ Instala dependencias
4. ✅ Aplica migraciones
5. ✅ Recolecta archivos estáticos
6. ✅ Reinicia la aplicación

**Ver**: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) para deployments normales

---

## 🔐 Seguridad

### Archivos Sensibles (NO en Git)

- `.env` - Variables de entorno con credenciales
- `backup.sh` - Script con credenciales de base de datos
- `passenger_wsgi.py` - Configuración WSGI con rutas del servidor
- `media/` - Archivos subidos por usuarios
- `private_media/` - Documentos tributarios y vouchers
- `staticfiles/` - Archivos estáticos recolectados

### Plantillas Incluidas (SÍ en Git)

- `.env.example` - Plantilla de variables de entorno
- `backup.sh.example` - Plantilla de backup sin credenciales
- `passenger_wsgi.py.example` - Plantilla de configuración WSGI

**⚠️ Importante**: Al hacer deployment, el script preserva automáticamente los archivos con credenciales y configuraciones del servidor.

---

## 📊 Comandos Útiles

### Desarrollo
```bash
python manage.py runserver              # Servidor de desarrollo
python manage.py makemigrations         # Crear migraciones
python manage.py migrate                # Aplicar migraciones
python manage.py shell                  # Shell interactivo
python manage.py createsuperuser        # Crear admin
```

### Producción
```bash
bash deploy.sh                          # Actualizar aplicación
bash backup.sh                          # Backup manual
tail -f ~/logs/minerp.log              # Ver logs en tiempo real
touch ~/minerp/tmp/restart.txt         # Reiniciar sin deploy
```

---

## 🆘 Solución de Problemas

### La aplicación no carga (Error 500)
```bash
tail -100 ~/logs/minerp.log
touch ~/minerp/tmp/restart.txt
```

### CSS no carga
```bash
cd ~/minerp
python manage.py collectstatic --noinput --settings=minerp.settings.production
touch tmp/restart.txt
```

### Cambios no se reflejan
```bash
cd ~/minerp
git pull
find . -name "*.pyc" -delete
touch tmp/restart.txt
```

**Ver más**: [docs/QUICK_REFERENCE.md](docs/QUICK_REFERENCE.md)

---

## 📈 Próximos Pasos (Fase 2)

- [ ] Módulo Almacén
- [ ] Módulo Inventario
- [ ] Sistema de notificaciones
- [ ] Reportes PDF automáticos
- [ ] Integración SUNAT
- [ ] Dashboard analítico

---

## 👨‍💻 Desarrollo

**Desarrollador**: José María Núñez
**Framework**: Django 5.2+
**Python**: 3.11+

---

## 📄 Licencia

MIT License - See LICENSE file for details
