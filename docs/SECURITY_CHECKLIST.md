# 🔒 CHECKLIST DE SEGURIDAD PRE-DEPLOYMENT - MinERP

**Fecha**: _______________
**Responsable**: _______________
**Servidor**: _______________

---

## ✅ NIVEL CRÍTICO (OBLIGATORIO)

### 1. Configuración de Django

- [ ] **DEBUG = False** en producción
  ```bash
  # Verificar en .env:
  DEBUG=False
  ```

- [ ] **SECRET_KEY única y segura** (50+ caracteres aleatorios)
  ```bash
  # Generar nueva:
  python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
  ```

- [ ] **ALLOWED_HOSTS configurado** con dominio real
  ```bash
  # En .env:
  ALLOWED_HOSTS=minerp.tudominio.com,www.minerp.tudominio.com,IP-servidor
  ```

### 2. Base de Datos

- [ ] **Usuario de BD con privilegios limitados** (no usar root)
  ```sql
  CREATE USER 'minerp_user'@'localhost' IDENTIFIED BY 'password_seguro';
  GRANT ALL PRIVILEGES ON minerp_prod.* TO 'minerp_user'@'localhost';
  ```

- [ ] **Contraseña de BD fuerte** (12+ caracteres, mezcla)

- [ ] **Backup automático configurado** (cron job diario)
  ```bash
  # Verificar en cPanel > Cron Jobs:
  0 2 * * * /home/usuario/minerp/backup.sh
  ```

### 3. Archivos y Permisos

- [ ] **.env NO está en Git** (verificar .gitignore)
  ```bash
  # Verificar:
  cat .gitignore | grep .env
  ```

- [ ] **Archivos sensibles protegidos**
  ```bash
  # private_media NO accesible por URL
  # Crear .htaccess en private_media/
  ```

- [ ] **Permisos correctos en servidor**
  ```bash
  # Archivos Python: 644
  find . -name "*.py" -exec chmod 644 {} \;

  # Directorios: 755
  find . -type d -exec chmod 755 {} \;

  # Media: 755 (Django necesita escribir)
  chmod -R 755 media/ private_media/
  ```

### 4. HTTPS y SSL

- [ ] **Certificado SSL instalado** (Let's Encrypt en cPanel)

- [ ] **Redirección HTTP → HTTPS** configurada
  ```apache
  # Ya configurado en production.py
  SECURE_SSL_REDIRECT = True
  ```

- [ ] **Cookies seguras activadas**
  ```python
  # Ya configurado en production.py
  SESSION_COOKIE_SECURE = True
  CSRF_COOKIE_SECURE = True
  ```

### 5. Usuarios y Accesos

- [ ] **Contraseña de superusuario cambiada**
  ```bash
  python manage.py changepassword admin
  ```

- [ ] **Usuarios de prueba eliminados**

- [ ] **Permisos de usuarios configurados** (Gerencia, RH, Finanzas, Socios)

---

## ⚠️ NIVEL IMPORTANTE (ALTAMENTE RECOMENDADO)

### 6. Seguridad Adicional

- [ ] **Rate limiting instalado** (django-ratelimit)
  ```bash
  pip install django-ratelimit
  # Configurar en settings
  ```

- [ ] **Protección contra intentos de login** (django-axes)
  ```bash
  pip install django-axes
  # Limita intentos de login fallidos
  ```

- [ ] **Validación de archivos subidos mejorada**
  ```bash
  pip install python-magic
  # Valida tipo real de archivos
  ```

### 7. Monitoreo y Logs

- [ ] **Carpeta logs/ creada**
  ```bash
  mkdir -p ~/minerp/logs
  chmod 755 ~/minerp/logs
  ```

- [ ] **Logs configurados** (ya en production.py)

- [ ] **Revisar logs periódicamente**
  ```bash
  # Configurar revisión semanal
  tail -100 ~/logs/minerp.log
  ```

### 8. Backups

- [ ] **Script de backup probado manualmente**
  ```bash
  bash ~/minerp/backup.sh
  # Verificar que crea archivos en ~/backups/minerp/
  ```

- [ ] **Restauración probada** (al menos una vez)
  ```bash
  # Probar restaurar un backup en BD de prueba
  ```

- [ ] **Backups externos configurados** (opcional: Google Drive, Dropbox)

---

## 🔵 NIVEL OPCIONAL (MEJORAS)

### 9. Hardening Avanzado

- [ ] **2FA para admin** (django-otp)

- [ ] **Auditoría de accesos** (django-simple-history)

- [ ] **IP whitelisting para /admin/** (configurar en .htaccess)
  ```apache
  # Solo permitir IPs específicas en /admin/
  ```

### 10. Performance

- [ ] **Caché configurado** (Redis/Memcached)

- [ ] **CDN para archivos estáticos** (opcional)

- [ ] **Compresión Gzip activada**

### 11. Notificaciones

- [ ] **Email configurado** para notificaciones críticas

- [ ] **Alertas de errores 500** configuradas

---

## 📋 VERIFICACIÓN FINAL

### Pre-Deploy (En desarrollo local)

- [ ] `python manage.py check --deploy` sin errores
- [ ] Todas las migraciones aplicadas
- [ ] Tests críticos pasando
- [ ] Datos de prueba listos para importar

### Post-Deploy (En servidor)

- [ ] Aplicación accesible en dominio
- [ ] Admin panel cargando correctamente
- [ ] Login funcionando
- [ ] Archivos estáticos cargando
- [ ] Subida de archivos funcionando
- [ ] Base de datos conectada
- [ ] Logs sin errores críticos

### Pruebas Funcionales

- [ ] **Personal**: Crear trabajador de prueba
- [ ] **Personal**: Procesar pago de prueba
- [ ] **Finanzas**: Crear egreso de prueba
- [ ] **Finanzas**: Subir documento de prueba
- [ ] **Dashboard**: Estados calculándose correctamente
- [ ] **Permisos**: Usuarios con accesos correctos

---

## 🚨 EN CASO DE PROBLEMAS

### Si la aplicación no carga:

1. Revisar logs: `tail -50 ~/logs/minerp.log`
2. Revisar logs de Passenger: `tail -50 ~/logs/passenger.log`
3. Verificar .env: `cat ~/minerp/.env` (variables correctas)
4. Reiniciar: `touch ~/minerp/tmp/restart.txt`

### Si hay error de BD:

1. Verificar credenciales en .env
2. Verificar que BD existe: `mysql -u minerp_user -p`
3. Verificar permisos de usuario: `SHOW GRANTS FOR 'minerp_user'@'localhost';`

### Si archivos no cargan:

1. Verificar STATIC_ROOT y MEDIA_ROOT en .env
2. Re-ejecutar: `python manage.py collectstatic`
3. Verificar permisos: `ls -la media/ static/`

---

## 📞 CONTACTOS DE EMERGENCIA

**Desarrollador**: José María Núñez
**Hosting**: _______________
**Cliente**: Demo Mining Corp S.A.C.

---

## ✅ FIRMA DE APROBACIÓN

**Checklist completado por**: _______________
**Fecha**: _______________
**Firma**: _______________

**Deployment aprobado por**: _______________
**Fecha**: _______________
**Firma**: _______________

---

**IMPORTANTE**: Guardar este checklist completado para futuros deployments y auditorías.