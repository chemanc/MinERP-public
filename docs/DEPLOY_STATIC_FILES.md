# Solución: Archivos estáticos sin cargar en producción

## Problema
El sitio en producción carga sin estilos CSS/JavaScript porque Django en producción **NO sirve archivos estáticos automáticamente** (solo lo hace en desarrollo con `DEBUG=True`).

## ⚠️ Errores Comunes

### Error 1: "You're using the staticfiles app without having set the STATIC_ROOT setting"
**Causa:** Falta configurar `STATIC_ROOT` en el archivo `.env` del servidor.

**Solución:** Agregar a `.env` en el servidor:
```bash
STATIC_ROOT=/home/your-cpanel-user/__apps__/minerp/staticfiles
```

### Error 2: "The directory '/path/to/static' in STATICFILES_DIRS does not exist"
**Causa:** Warning inofensivo - la carpeta `static/` del proyecto no se usa en producción.

**Solución:** Ignorar este warning o crear la carpeta vacía si molesta.

## Solución en el Servidor

### Paso 0: Configurar .env (IMPORTANTE)

Antes de ejecutar collectstatic, asegúrate de tener configurado en tu archivo `.env` del servidor:

```bash
# En /home/your-cpanel-user/__apps__/minerp/.env
STATIC_ROOT=/home/your-cpanel-user/__apps__/minerp/staticfiles
MEDIA_ROOT=/home/your-cpanel-user/__apps__/minerp/media
PRIVATE_MEDIA_ROOT=/home/your-cpanel-user/__apps__/minerp/private_media
```

**Nota:** Usa rutas absolutas, no relativas.

### Paso 1: Ejecutar collectstatic

Conéctate al servidor y ejecuta en el directorio del proyecto:

```bash
# Activar entorno virtual
source venv_minerp/bin/activate  # En Linux
# O en Windows: venv_minerp\Scripts\activate

# Ejecutar collectstatic
python manage.py collectstatic --noinput

# Esto copiará todos los archivos estáticos a la carpeta definida en STATIC_ROOT
```

**Qué hace este comando:**
- Recopila todos los archivos estáticos de:
  - `static/` (carpeta raíz del proyecto)
  - `apps/*/static/` (carpetas static de cada app)
  - Archivos estáticos del admin de Django
- Los copia a la carpeta `STATIC_ROOT` (por defecto: `staticfiles/`)

### Paso 2: Configurar el servidor web

Debes configurar tu servidor web (Nginx, Apache, etc.) para servir archivos estáticos directamente.

#### Si usas **Nginx**:

Agrega esto a tu configuración de Nginx (normalmente en `/etc/nginx/sites-available/minerp`):

```nginx
server {
    listen 80;
    server_name tu-dominio.com;

    # Ruta al proyecto
    root /ruta/al/proyecto/minERP;

    # Servir archivos estáticos
    location /static/ {
        alias /ruta/al/proyecto/minERP/staticfiles/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    # Servir archivos media
    location /media/ {
        alias /ruta/al/proyecto/minERP/media/;
        expires 7d;
    }

    # Proxy al servidor Django (Gunicorn/uWSGI)
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Luego reinicia Nginx:
```bash
sudo systemctl restart nginx
```

#### Si usas **Apache**:

Agrega esto a tu configuración de Apache:

```apache
<VirtualHost *:80>
    ServerName tu-dominio.com

    # Servir archivos estáticos
    Alias /static /ruta/al/proyecto/minERP/staticfiles
    <Directory /ruta/al/proyecto/minERP/staticfiles>
        Require all granted
    </Directory>

    # Servir archivos media
    Alias /media /ruta/al/proyecto/minERP/media
    <Directory /ruta/al/proyecto/minERP/media>
        Require all granted
    </Directory>

    # Proxy al servidor Django
    ProxyPass /static !
    ProxyPass /media !
    ProxyPass / http://127.0.0.1:8000/
    ProxyPassReverse / http://127.0.0.1:8000/
</VirtualHost>
```

Luego reinicia Apache:
```bash
sudo systemctl restart apache2
```

### Paso 3: Verificar permisos

Asegúrate de que el servidor web tiene permisos para leer los archivos:

```bash
# Dar permisos de lectura a la carpeta staticfiles
chmod -R 755 staticfiles/
chmod -R 755 media/

# Si usas Nginx/Apache, el usuario debe poder leer
chown -R www-data:www-data staticfiles/  # En Ubuntu/Debian
# O
chown -R nginx:nginx staticfiles/  # En CentOS/RHEL
```

## Verificación Rápida

### ¿Dónde están mis archivos estáticos?

Verifica las rutas en el archivo `.env` del servidor:

```bash
# Debe existir esta variable
STATIC_ROOT=/ruta/completa/al/proyecto/minERP/staticfiles
```

### Comprobar que collectstatic funcionó:

```bash
ls -la staticfiles/
# Deberías ver carpetas como:
# - admin/  (archivos del Django Admin)
# - css/
# - js/
# - etc.
```

### Probar manualmente en el navegador:

Intenta acceder directamente a un archivo estático:
```
https://tu-dominio.com/static/admin/css/base.css
```

Si este archivo carga correctamente, la configuración está bien.

## Solución Temporal (NO recomendada para producción)

Si necesitas una solución rápida TEMPORAL mientras configuras el servidor web:

1. Edita `minerp/settings/production.py`
2. **TEMPORALMENTE** cambia `DEBUG = True`
3. Reinicia el servidor Django

**⚠️ ADVERTENCIA:** Esto NO es seguro en producción. Solo hazlo para verificar que el problema es de archivos estáticos y luego vuelve a `DEBUG = False` y configura correctamente el servidor web.

## Automatización Futura

Agrega esto a tu script de deploy para que siempre ejecute collectstatic:

```bash
#!/bin/bash
# deploy.sh

echo "Activando entorno virtual..."
source venv_minerp/bin/activate

echo "Pulling latest code..."
git pull origin main

echo "Instalando dependencias..."
pip install -r requirements.txt

echo "Ejecutando migraciones..."
python manage.py migrate --noinput

echo "Recopilando archivos estáticos..."
python manage.py collectstatic --noinput --clear

echo "Reiniciando servidor..."
sudo systemctl restart gunicorn
sudo systemctl restart nginx

echo "Deploy completado!"
```

## Referencias

- [Django Static Files](https://docs.djangoproject.com/en/5.0/howto/static-files/deployment/)
- [Deploying Django](https://docs.djangoproject.com/en/5.0/howto/deployment/)
