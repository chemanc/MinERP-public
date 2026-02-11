# 🚀 GUÍA COMPLETA DE DEPLOYMENT - MinERP

**Sistema**: MinERP v1.0
**Cliente**: Demo Mining Corp S.A.C.
**Servidor**: cPanel con Python habilitado

---

## 📑 ÍNDICE

1. [Preparación Pre-Deployment](#1-preparación-pre-deployment)
2. [Deployment Inicial (Primera Vez)](#2-deployment-inicial-primera-vez)
3. [Actualizaciones Posteriores](#3-actualizaciones-posteriores)
4. [Estrategia de Testing](#4-estrategia-de-testing)
5. [Troubleshooting](#5-troubleshooting)

---

## 1️⃣ PREPARACIÓN PRE-DEPLOYMENT

### A. En tu PC Local (Desarrollo)

#### ✅ Paso 1: Verificar que todo funciona

```bash
# Activar entorno virtual
cd c:\developer\minERP
venv_minerp\Scripts\activate

# Verificar configuración de producción
python manage.py check --deploy --settings=minerp.settings.production

# Ejecutar tests (si los tienes)
python manage.py test

# Generar requirements actualizado
pip freeze > requirements.txt
```

#### ✅ Paso 2: Preparar repositorio Git

```bash
# Asegurarte que todo está commiteado
git status

# Commit de cambios pendientes
git add .
git commit -m "Preparación para deployment inicial"

# Push a repositorio remoto (GitHub/GitLab)
git push origin main
```

**⚠️ IMPORTANTE**: Si no tienes repositorio remoto, créalo:

```bash
# En GitHub/GitLab: Crear nuevo repositorio "minerp"

# En tu PC:
git remote add origin https://github.com/tu-usuario/minerp.git
git branch -M main
git push -u origin main
```

#### ✅ Paso 3: Generar SECRET_KEY para producción

```bash
# Ejecutar en tu PC:
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

# Copiar el resultado, lo usarás después
```

#### ✅ Paso 4: Verificar archivos con plantillas

El proyecto usa un sistema de plantillas para archivos con datos sensibles:

**Archivos que NO están en Git** (servidor específico):
- `.env` → Usar plantilla `.env.example`
- `backup.sh` → Usar plantilla `backup.sh.example`
- `passenger_wsgi.py` → Usar plantilla `passenger_wsgi.py.example`

**Proceso automático en deployment**:
- El script `deploy.sh` preserva automáticamente estos archivos en el servidor
- NO se sobrescriben durante `git pull`
- Solo necesitas configurarlos UNA VEZ en el deployment inicial

**Ver documentación específica**:
- [BACKUP_SETUP.md](BACKUP_SETUP.md) - Configuración de backups
- [README_DEPLOYMENT.md](README_DEPLOYMENT.md) - Guía completa paso a paso

---

### B. En cPanel (Servidor)

#### ✅ Paso 5: Crear Base de Datos MySQL

1. **Entrar a cPanel** → MySQL® Databases

2. **Crear nueva base de datos**:
   - Nombre: `minerp_prod`
   - Charset: `utf8mb4`
   - Collation: `utf8mb4_unicode_ci`

3. **Crear usuario de base de datos**:
   - Usuario: `minerp_user`
   - Contraseña: **[Generar contraseña fuerte]** ⚠️ Guárdarla

4. **Asignar usuario a base de datos**:
   - Seleccionar: `minerp_user` → `minerp_prod`
   - Privilegios: **TODOS** ✅

5. **Verificar conexión**:
   ```bash
   # En terminal SSH o cPanel Terminal
   mysql -u minerp_user -p minerp_prod
   # Debería conectar sin errores
   ```

#### ✅ Paso 5: Configurar Aplicación Python

1. **Entrar a cPanel** → Setup Python App

2. **Crear nueva aplicación**:
   - Python version: `3.11` (o superior disponible)
   - Application root: `/home/usuario/minerp`
   - Application URL: `/` (o `/minerp` si prefieres)
   - Application startup file: `passenger_wsgi.py`
   - Application Entry point: `application`

3. **Anotar ruta del virtualenv**:
   - Ejemplo: `/home/usuario/virtualenv/minerp/3.11`
   - La necesitarás para los scripts

---

## 2️⃣ DEPLOYMENT INICIAL (PRIMERA VEZ)

### A. Clonar Código desde Git

#### ✅ Paso 6: Acceder por SSH

```bash
# Conectar a tu servidor (ajusta usuario e IP)
ssh usuario@tu-servidor.com

# O usa Terminal en cPanel
```

#### ✅ Paso 7: Clonar repositorio

```bash
# Ir a home directory
cd ~

# Clonar proyecto
git clone https://github.com/tu-usuario/minerp.git

# Entrar al directorio
cd minerp

# Verificar que está todo
ls -la
# Deberías ver: manage.py, apps/, requirements.txt, etc.
```

---

### B. Configurar Entorno Virtual

#### ✅ Paso 8: Activar virtualenv de cPanel

```bash
# Activar entorno virtual (ajusta ruta según tu cPanel)
source ~/virtualenv/minerp/3.11/bin/activate

# Verificar que está activado (debería aparecer (minerp))
which python
# Debería mostrar: /home/usuario/virtualenv/minerp/3.11/bin/python
```

#### ✅ Paso 9: Instalar dependencias

```bash
# Asegurarse de estar en el directorio del proyecto
cd ~/minerp

# Instalar todas las dependencias
pip install -r requirements.txt

# Verificar instalación
pip list
# Deberías ver: Django, mysqlclient, gunicorn, etc.
```

---

### C. Configurar Variables de Entorno

#### ✅ Paso 10: Crear archivo .env en servidor

```bash
# Crear archivo .env
nano .env
```

**Contenido del .env (ajusta valores)**:

```bash
# PRODUCCIÓN
DEBUG=False

# SECRET_KEY (usar la que generaste en Paso 3)
SECRET_KEY=tu-clave-secreta-generada-de-50-caracteres

# HOSTS (ajusta a tu dominio)
ALLOWED_HOSTS=minerp.tudominio.com,www.minerp.tudominio.com,IP-del-servidor

# BASE DE DATOS (valores del Paso 4)
DB_NAME=minerp_prod
DB_USER=minerp_user
DB_PASSWORD=contraseña-que-creaste-en-paso-4
DB_HOST=localhost
DB_PORT=3306

# RUTAS (ajusta usuario)
STATIC_ROOT=/home/usuario/minerp/staticfiles
MEDIA_ROOT=/home/usuario/minerp/media
PRIVATE_MEDIA_ROOT=/home/usuario/minerp/private_media

# APIs EXTERNAS (copiar de tu .env local)
DECOLECTA_API_TOKEN=tu-token-decolecta
CURRENCYAPI_TOKEN=tu-token-currencyapi
```

**Guardar**: `Ctrl + O`, Enter, `Ctrl + X`

---

### D. Configurar Base de Datos

#### ✅ Paso 11: Aplicar migraciones

```bash
# Asegurarse de estar en directorio del proyecto
cd ~/minerp

# Activar virtualenv si no está
source ~/virtualenv/minerp/3.11/bin/activate

# Aplicar migraciones
python manage.py migrate --settings=minerp.settings.production

# Deberías ver:
# Running migrations:
#   Applying contenttypes.0001_initial... OK
#   Applying auth.0001_initial... OK
#   Applying personal.0001_initial... OK
#   ...
```

#### ✅ Paso 12: Crear superusuario

```bash
python manage.py createsuperuser --settings=minerp.settings.production

# Ingresar:
# - Username: admin
# - Email: tu-email@ejemplo.com
# - Password: [contraseña fuerte] ⚠️ Guárdarla
# - Password (again): [repetir]
```

#### ✅ Paso 13: Recolectar archivos estáticos

```bash
python manage.py collectstatic --settings=minerp.settings.production --noinput

# Deberías ver:
# X static files copied to '/home/usuario/minerp/staticfiles'
```

---

### E. Configurar Archivos Protegidos

#### ✅ Paso 14: Proteger private_media

```bash
# Crear .htaccess en private_media
nano ~/minerp/private_media/.htaccess
```

**Contenido**:
```apache
Order Deny,Allow
Deny from all
```

**Guardar**: `Ctrl + O`, Enter, `Ctrl + X`

#### ✅ Paso 15: Crear carpeta de logs

```bash
mkdir -p ~/logs
chmod 755 ~/logs

mkdir -p ~/minerp/logs
chmod 755 ~/minerp/logs
```

---

### F. Configurar passenger_wsgi.py

#### ✅ Paso 16: Ajustar rutas en passenger_wsgi.py

```bash
nano ~/minerp/passenger_wsgi.py
```

**Ajustar línea 20** (ruta del virtualenv):
```python
INTERP = os.path.expanduser("~/virtualenv/minerp/3.11/bin/python")
```

**Guardar**: `Ctrl + O`, Enter, `Ctrl + X`

---

### G. Iniciar Aplicación

#### ✅ Paso 17: Reiniciar aplicación

```bash
# Crear directorio tmp si no existe
mkdir -p ~/minerp/tmp

# Reiniciar (Passenger detecta este cambio)
touch ~/minerp/tmp/restart.txt
```

#### ✅ Paso 18: Verificar que funciona

1. **Abrir navegador**: `https://tu-dominio.com`

2. **Deberías ver**: Página de inicio de Django o tu aplicación

3. **Probar admin**: `https://tu-dominio.com/admin/`

4. **Login** con el superusuario creado en Paso 12

5. **Verificar módulos**: Personal, Finanzas deben estar accesibles

---

### H. Configurar Backups Automáticos

#### ✅ Paso 19: Configurar script de backup

```bash
# Editar script de backup
nano ~/minerp/backup.sh
```

**Ajustar línea 32** (contraseña de BD):
```bash
DB_PASSWORD="contraseña-del-paso-4"
```

**Guardar**: `Ctrl + O`, Enter, `Ctrl + X`

**Dar permisos de ejecución**:
```bash
chmod +x ~/minerp/backup.sh
```

**Probar manualmente**:
```bash
bash ~/minerp/backup.sh
# Verificar que crea archivos en ~/backups/minerp/
```

#### ✅ Paso 20: Configurar Cron Job

1. **En cPanel** → Cron Jobs

2. **Agregar nuevo cron**:
   - Minuto: `0`
   - Hora: `2`
   - Día: `*`
   - Mes: `*`
   - Día de la semana: `*`
   - Comando: `/home/usuario/minerp/backup.sh`

3. **Guardar**

**Resultado**: Backup automático diario a las 2 AM

---

## 3️⃣ ACTUALIZACIONES POSTERIORES

### Método A: Actualización Manual (Simple)

#### Para cambios pequeños (1-2 archivos)

```bash
# 1. Conectar por SSH
ssh usuario@servidor

# 2. Ir al proyecto
cd ~/minerp

# 3. Activar virtualenv
source ~/virtualenv/minerp/3.11/bin/activate

# 4. Actualizar código
git pull origin main

# 5. Si hay nuevas dependencias
pip install -r requirements.txt

# 6. Si hay nuevas migraciones
python manage.py migrate --settings=minerp.settings.production

# 7. Actualizar estáticos si cambiaron
python manage.py collectstatic --settings=minerp.settings.production --noinput

# 8. Reiniciar
touch tmp/restart.txt

# 9. Verificar
tail -50 ~/logs/minerp.log
```

---

### Método B: Actualización Automatizada (Recomendado)

#### Usando script deploy.sh

```bash
# 1. En tu PC: Hacer commit y push
git add .
git commit -m "Descripción del cambio"
git push origin main

# 2. En servidor: Ejecutar script
ssh usuario@servidor
cd ~/minerp
bash deploy.sh

# El script hace TODO automáticamente:
# - Git pull
# - Instala dependencias
# - Aplica migraciones
# - Recolecta estáticos
# - Reinicia aplicación
```

**Tiempo estimado**: 2-3 minutos

---

### Método C: Actualización con Testing Previo

#### Para cambios críticos

```bash
# 1. En tu PC: Probar con datos de producción
# (Ver sección 4: Estrategia de Testing)

# 2. Crear backup antes de actualizar
ssh usuario@servidor
bash ~/minerp/backup.sh

# 3. Anotar versión actual por si necesitas rollback
cd ~/minerp
git log -1 --oneline
# Ejemplo: a1b2c3d Último commit estable

# 4. Actualizar
bash deploy.sh

# 5. Si algo falla, rollback
git checkout a1b2c3d  # Hash del paso 3
touch tmp/restart.txt
```

---

## 4️⃣ ESTRATEGIA DE TESTING

### A. Testing Local (Desarrollo Normal)

**Para desarrollo diario con datos ficticios**:

```bash
# En tu PC
cd c:\developer\minERP
venv_minerp\Scripts\activate

# Usar SQLite (rápido, no afecta producción)
# .env local:
DEBUG=True
DATABASE_URL=sqlite:///db.sqlite3

# Desarrollar y probar
python manage.py runserver
```

---

### B. Testing con Datos de Producción (Local)

**Para probar cambios críticos antes de subir**:

#### ✅ Paso 1: Descargar datos de producción

```bash
# En servidor
cd ~/minerp
mysqldump -u minerp_user -p minerp_prod > /tmp/minerp_backup.sql

# En tu PC (Git Bash o PowerShell)
scp usuario@servidor:/tmp/minerp_backup.sql c:\developer\minERP\backups\
```

#### ✅ Paso 2: Instalar MySQL local

1. Descargar XAMPP o MySQL Installer
2. Instalar MySQL
3. Iniciar servicio MySQL

#### ✅ Paso 3: Crear BD local con datos de producción

```bash
# En MySQL local
mysql -u root -p

CREATE DATABASE minerp_local_copy CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
EXIT;

# Importar dump
mysql -u root -p minerp_local_copy < c:\developer\minERP\backups\minerp_backup.sql
```

#### ✅ Paso 4: Configurar .env.staging

```bash
# Crear .env.staging
DEBUG=True
SECRET_KEY=clave-desarrollo

# Base de datos local con datos reales
DB_NAME=minerp_local_copy
DB_USER=root
DB_PASSWORD=tu-password-mysql-local
DB_HOST=localhost
DB_PORT=3306

# APIs (mismo que producción)
DECOLECTA_API_TOKEN=...
CURRENCYAPI_TOKEN=...
```

#### ✅ Paso 5: Probar con datos reales localmente

```bash
# Usar .env.staging
copy .env.staging .env

# Probar tus cambios
python manage.py runserver

# Hacer pruebas exhaustivas
# Los datos son reales pero NO afectas producción
```

#### ✅ Paso 6: Subir a producción cuando estés seguro

```bash
# Restaurar .env original
copy .env.development .env

# Commit y push
git add .
git commit -m "Cambio probado con datos de producción"
git push origin main

# En servidor
bash deploy.sh
```

---

### C. Testing Post-Deployment

**Verificar que todo funciona después de actualizar**:

```bash
# 1. Verificar que carga
curl https://tu-dominio.com
# Debería retornar HTML sin errores 500

# 2. Verificar admin
curl https://tu-dominio.com/admin/
# Debería retornar página de login

# 3. Revisar logs
tail -50 ~/logs/minerp.log
# No debería haber errores críticos

# 4. Pruebas funcionales manuales:
# - Login en admin
# - Crear trabajador de prueba
# - Procesar pago de prueba
# - Crear egreso de prueba
# - Verificar cálculos (dashboard)
```

---

## 5️⃣ TROUBLESHOOTING

### Problema: Aplicación no carga (Error 500)

**Solución**:

```bash
# 1. Revisar logs
tail -100 ~/logs/minerp.log
tail -100 ~/logs/passenger.log

# 2. Verificar .env
cat ~/minerp/.env
# Verificar que no haya errores de sintaxis

# 3. Verificar DB
python manage.py dbshell --settings=minerp.settings.production
# Debería conectar

# 4. Reiniciar
touch ~/minerp/tmp/restart.txt
```

---

### Problema: Error de Base de Datos

**Solución**:

```bash
# 1. Verificar credenciales
mysql -u minerp_user -p minerp_prod
# Si no conecta, revisar usuario/password en .env

# 2. Verificar que BD existe
mysql -u minerp_user -p
SHOW DATABASES;
# Debería aparecer minerp_prod

# 3. Aplicar migraciones
python manage.py migrate --settings=minerp.settings.production

# 4. Ver estado de migraciones
python manage.py showmigrations --settings=minerp.settings.production
```

---

### Problema: Archivos estáticos no cargan (sin CSS)

**Solución**:

```bash
# 1. Re-recolectar estáticos
python manage.py collectstatic --settings=minerp.settings.production --noinput --clear

# 2. Verificar permisos
ls -la ~/minerp/staticfiles
# Debería mostrar archivos con permisos 644

# 3. Verificar STATIC_ROOT en .env
cat .env | grep STATIC_ROOT
# Debería coincidir con la carpeta real

# 4. Reiniciar
touch ~/minerp/tmp/restart.txt
```

---

### Problema: No puedo subir archivos (media)

**Solución**:

```bash
# 1. Verificar permisos
ls -ld ~/minerp/media
ls -ld ~/minerp/private_media
# Deberían ser drwxr-xr-x (755)

# 2. Ajustar permisos si es necesario
chmod -R 755 ~/minerp/media
chmod -R 755 ~/minerp/private_media

# 3. Verificar MEDIA_ROOT en .env
cat .env | grep MEDIA_ROOT

# 4. Probar subida manual
cd ~/minerp/media
touch test.txt
# Si da error de permisos, contactar soporte cPanel
```

---

### Problema: Cambios no se reflejan

**Solución**:

```bash
# 1. Verificar que hiciste git pull
cd ~/minerp
git log -1
# Debería mostrar tu último commit

# 2. Limpiar cache de Python
find . -type d -name __pycache__ -exec rm -rf {} +
find . -name "*.pyc" -delete

# 3. Reiniciar FORZADO
mkdir -p tmp
touch tmp/restart.txt
sleep 5
touch tmp/restart.txt  # Dos veces para asegurar

# 4. Verificar versión del archivo
cat apps/personal/models.py | head -20
# Debería mostrar tus cambios
```

---

### Problema: Error "No module named 'mysqlclient'"

**Solución**:

```bash
# 1. Verificar virtualenv activado
which python
# Debe mostrar: ~/virtualenv/minerp/3.11/bin/python

# 2. Reinstalar mysqlclient
pip uninstall mysqlclient
pip install mysqlclient

# 3. Si falla, instalar dependencias del sistema
# Contactar soporte de cPanel para instalar:
# - mysql-devel
# - python3-devel
```

---

## 📞 SOPORTE

### Contactos

**Desarrollador**: José María Núñez
**Email**: [tu-email]
**Hosting**: [proveedor-hosting]

### Recursos

- **Django Docs**: https://docs.djangoproject.com/
- **cPanel Docs**: https://docs.cpanel.net/
- **Git Docs**: https://git-scm.com/doc

---

## ✅ CHECKLIST RÁPIDO

**Deployment Inicial**:
- [ ] BD MySQL creada
- [ ] Python App configurada
- [ ] Código clonado
- [ ] Dependencias instaladas
- [ ] .env configurado
- [ ] Migraciones aplicadas
- [ ] Superusuario creado
- [ ] Estáticos recolectados
- [ ] Aplicación reiniciada
- [ ] Backup configurado

**Actualización**:
- [ ] Backup antes de actualizar
- [ ] Git pull
- [ ] Dependencias actualizadas
- [ ] Migraciones aplicadas
- [ ] Estáticos recolectados
- [ ] Aplicación reiniciada
- [ ] Verificación funcional

---

**¡Éxito en tu deployment!** 🚀