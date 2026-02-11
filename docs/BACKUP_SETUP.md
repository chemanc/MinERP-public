# Configuración de Backup Automático

## ⚠️ IMPORTANTE: Primera configuración en servidor

El archivo `backup.sh` contiene credenciales sensibles y **NO debe estar en Git**. Por eso usamos un sistema de plantillas.

---

## 📋 Pasos de Configuración (Solo primera vez)

### 1. Conectar al Servidor

```bash
ssh tu-usuario@servidor
cd ~/minerp
```

### 2. Crear backup.sh desde la plantilla

```bash
cp backup.sh.example backup.sh
```

### 3. Editar y completar credenciales

```bash
nano backup.sh
```

Completar las siguientes variables:

```bash
# Directorios (ajustar según tu usuario)
PROJECT_DIR="/home/TU_USUARIO/__apps__/minerp"
BACKUP_DIR="/home/TU_USUARIO/backups/minerp"
LOGS_DIR="/home/TU_USUARIO/logs"

# Base de datos (completar con credenciales reales)
DB_NAME="nombre_base_datos"
DB_USER="usuario_base_datos"
DB_PASSWORD="contraseña_base_datos"
```

### 4. Dar permisos de ejecución

```bash
chmod +x backup.sh
```

### 5. Probar manualmente

```bash
bash backup.sh
```

Revisar que se crearon los archivos en:
```bash
ls -lh ~/backups/minerp/
```

### 6. Configurar Cron Job (Backups automáticos)

En cPanel → Cron Jobs, agregar:

```
0 2 * * * /home/TU_USUARIO/__apps__/minerp/backup.sh
```

Esto ejecuta el backup diariamente a las 2 AM.

---

## 🔄 Actualizaciones Futuras

**El archivo `backup.sh` del servidor NO se sobrescribe** durante `deploy.sh`.

El script de deployment automáticamente:
1. Guarda el `backup.sh` actual antes del `git pull`
2. Restaura el `backup.sh` del servidor después del `git pull`

Esto preserva tus credenciales en el servidor.

---

## 📁 Archivos de Backup Generados

Cada ejecución crea 3 archivos:

```
~/backups/minerp/
├── db_minerp_20251022_020000.sql.gz       # Base de datos
├── media_minerp_20251022_020000.tar.gz    # Archivos media
└── private_media_minerp_20251022_020000.tar.gz  # Archivos privados
```

**Retención**: 30 días (configurable en `RETENTION_DAYS`)

---

## 📊 Verificar Backups

### Ver backups disponibles
```bash
ls -lh ~/backups/minerp/
```

### Ver últimos logs
```bash
tail -50 ~/logs/backup_$(date +%Y-%m-%d).log
```

### Verificar espacio total
```bash
du -sh ~/backups/minerp/
```

---

## 🔧 Restaurar desde Backup

### Restaurar Base de Datos

```bash
# 1. Ver backups disponibles
ls -lh ~/backups/minerp/db_minerp_*.sql.gz

# 2. Descomprimir
gunzip ~/backups/minerp/db_minerp_20251022_020000.sql.gz

# 3. Restaurar
mysql -u usuario_bd -p nombre_bd < ~/backups/minerp/db_minerp_20251022_020000.sql

# 4. Reiniciar app
touch ~/minerp/tmp/restart.txt
```

### Restaurar Media Files

```bash
# 1. Ver backups disponibles
ls -lh ~/backups/minerp/media_minerp_*.tar.gz

# 2. Restaurar (reemplaza archivos actuales)
cd ~/minerp
tar -xzf ~/backups/minerp/media_minerp_20251022_020000.tar.gz
```

---

## ⚙️ Personalización

### Cambiar retención de backups

Editar `backup.sh` en servidor:
```bash
RETENTION_DAYS=60  # Cambiar de 30 a 60 días
```

### Agregar notificación por email

Descomentar al final de `backup.sh`:
```bash
echo "Backup MinERP completado" | mail -s "Backup Exitoso" tu-email@ejemplo.com
```

### Subir a almacenamiento externo

Instalar `rclone` y configurar:
```bash
rclone copy "$BACKUP_DIR" remote:minerp-backups
```

---

## 🆘 Solución de Problemas

### Error: "mysqldump: command not found"
```bash
which mysqldump
# Si no existe, contactar soporte de hosting
```

### Error: "Access denied for user"
Verificar credenciales en `backup.sh`:
```bash
mysql -u usuario_bd -p nombre_bd
# Debería conectar correctamente
```

### Backups muy grandes
Comprimir solo cambios recientes:
```bash
# Modificar script para backup incremental
# O aumentar compresión: gzip -9
```

---

## 📞 Soporte

**Desarrollador**: José María Núñez
**Documentación**: [docs/](.)
**Deployment**: [DEPLOYMENT.md](DEPLOYMENT.md)
