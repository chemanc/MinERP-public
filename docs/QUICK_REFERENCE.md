# ⚡ GUÍA RÁPIDA DE REFERENCIA - MinERP

**Para consulta rápida durante operaciones diarias**

---

## 🚀 COMANDOS MÁS USADOS

### Actualizar Producción (Lo más común)

```bash
# Método automático (RECOMENDADO)
ssh usuario@servidor
cd ~/minerp
bash deploy.sh

# Método manual rápido
ssh usuario@servidor
cd ~/minerp
git pull && python manage.py migrate --settings=minerp.settings.production && touch tmp/restart.txt
```

---

### Revisar Logs

```bash
# Ver últimas 50 líneas
tail -50 ~/logs/minerp.log

# Ver en tiempo real
tail -f ~/logs/minerp.log

# Buscar errores
grep ERROR ~/logs/minerp.log
```

---

### Backup Manual

```bash
# Ejecutar backup ahora
bash ~/minerp/backup.sh

# Ver backups disponibles
ls -lh ~/backups/minerp/
```

---

### Reiniciar Aplicación

```bash
# Solo reiniciar (si no hay cambios de código)
touch ~/minerp/tmp/restart.txt
```

---

### Conectar a Base de Datos

```bash
# MySQL CLI
mysql -u minerp_user -p minerp_prod

# Desde Django shell
cd ~/minerp
source ~/virtualenv/minerp/3.11/bin/activate
python manage.py dbshell --settings=minerp.settings.production
```

---

## 🔧 SOLUCIONES RÁPIDAS

### ❌ Error 500 - Aplicación no carga

```bash
tail -100 ~/logs/minerp.log
touch ~/minerp/tmp/restart.txt
```

### ❌ CSS no carga

```bash
cd ~/minerp
python manage.py collectstatic --noinput --settings=minerp.settings.production
touch tmp/restart.txt
```

### ❌ Cambios no se reflejan

```bash
cd ~/minerp
git pull
find . -name "*.pyc" -delete
touch tmp/restart.txt
```

### ❌ Error de DB

```bash
cd ~/minerp
python manage.py migrate --settings=minerp.settings.production
```

---

## 📁 RUTAS IMPORTANTES

```bash
# Proyecto
~/minerp/

# Logs
~/logs/minerp.log
~/logs/passenger.log

# Backups
~/backups/minerp/

# Virtualenv
~/virtualenv/minerp/3.11/

# Base de datos
# (MySQL, no hay archivo físico accesible)
```

---

## 🔐 CREDENCIALES

**⚠️ COMPLETAR Y GUARDAR EN LUGAR SEGURO**

### Servidor
- Host: _______________
- Usuario SSH: _______________
- Password: _______________
- Panel: _______________

### Base de Datos
- BD: `minerp_prod`
- Usuario: `minerp_user`
- Password: _______________

### Django Admin
- URL: https://_______________/admin/
- Usuario: _______________
- Password: _______________

### Git
- Repo: _______________
- Usuario: _______________
- Token: _______________

---

## 📊 MÉTRICAS DE SALUD

### Verificar Estado del Sistema

```bash
# Espacio en disco
df -h

# Uso de memoria
free -m

# Procesos Python
ps aux | grep python

# Tamaño de BD
mysql -u minerp_user -p -e "SELECT table_schema AS 'Database', ROUND(SUM(data_length + index_length) / 1024 / 1024, 2) AS 'Size (MB)' FROM information_schema.tables WHERE table_schema = 'minerp_prod';"
```

---

## 🔄 FLUJO DE TRABAJO TÍPICO

### Desarrollo → Producción

```bash
# 1. En tu PC (desarrollo)
git add .
git commit -m "Descripción del cambio"
git push origin main

# 2. En servidor (producción)
ssh usuario@servidor
cd ~/minerp
bash deploy.sh

# 3. Verificar
curl https://tu-dominio.com
# O revisar en navegador
```

---

## 🆘 EMERGENCIAS

### Rollback (Volver a versión anterior)

```bash
ssh usuario@servidor
cd ~/minerp

# Ver últimos commits
git log --oneline -10

# Volver a commit específico
git checkout HASH-DEL-COMMIT

# Reiniciar
touch tmp/restart.txt

# Cuando todo esté bien, volver a main
git checkout main
```

### Restaurar Backup de BD

```bash
# 1. Ver backups disponibles
ls -lh ~/backups/minerp/db_minerp_*.sql.gz

# 2. Descomprimir
gunzip ~/backups/minerp/db_minerp_FECHA.sql.gz

# 3. Restaurar
mysql -u minerp_user -p minerp_prod < ~/backups/minerp/db_minerp_FECHA.sql

# 4. Reiniciar app
touch ~/minerp/tmp/restart.txt
```

---

## 📞 CONTACTOS DE SOPORTE

**Desarrollador**: José María Núñez
**Teléfono**: _______________
**Email**: _______________

**Hosting**: _______________
**Soporte**: _______________

**Cliente**: Demo Mining Corp
**Contacto**: _______________

---

## 📝 NOTAS RÁPIDAS

### Configuraciones Importantes

```bash
# Entorno de producción
export DJANGO_SETTINGS_MODULE=minerp.settings.production

# Activar virtualenv
source ~/virtualenv/minerp/3.11/bin/activate

# Ruta completa del proyecto
/home/usuario/minerp
```

### Permisos Correctos

```bash
# Código: 644
# Directorios: 755
# Media: 755 (Django escribe)
# Scripts .sh: 755 (ejecutables)
```

---

**Última actualización**: _______________
**Versión MinERP**: 1.0