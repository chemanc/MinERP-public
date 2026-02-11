#!/bin/bash

# ====================================================================
# SCRIPT DE DEPLOYMENT AUTOMATIZADO PARA MinERP
# ====================================================================
#
# Este script automatiza el proceso de actualización en producción.
# Ejecutar desde SSH en el servidor cPanel.
#
# Uso:
#   bash deploy.sh
#
# ====================================================================

set -e  # Detener si hay errores

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}=====================================================================${NC}"
echo -e "${BLUE}  MinERP - Script de Deployment Automático${NC}"
echo -e "${BLUE}=====================================================================${NC}\n"

# ====================================================================
# 1. VERIFICACIONES PREVIAS
# ====================================================================

echo -e "${YELLOW}[1/8]${NC} Verificando directorio del proyecto..."

if [ ! -f "manage.py" ]; then
    echo -e "${RED}❌ Error: No se encontró manage.py${NC}"
    echo -e "${RED}   Ejecuta este script desde el directorio raíz del proyecto${NC}"
    exit 1
fi

echo -e "${GREEN}✓${NC} Directorio correcto\n"

# ====================================================================
# 1.5. PRESERVAR ARCHIVOS CON DATOS SENSIBLES
# ====================================================================

echo -e "${YELLOW}[1.5/8]${NC} Preservando archivos con datos sensibles del servidor..."

# Crear respaldo temporal de archivos específicos del servidor (no sobrescribir con Git)
if [ -f "backup.sh" ]; then
    echo -e "   Guardando backup.sh actual del servidor..."
    cp backup.sh backup.sh.server_backup
fi

if [ -f "passenger_wsgi.py" ]; then
    echo -e "   Guardando passenger_wsgi.py actual del servidor..."
    cp passenger_wsgi.py passenger_wsgi.py.server_backup
fi

echo -e "${GREEN}✓${NC} Archivos sensibles preservados\n"

# ====================================================================
# 2. ACTUALIZAR CÓDIGO DESDE GIT
# ====================================================================

echo -e "${YELLOW}[2/8]${NC} Actualizando código desde Git..."

# Guardar cambios locales si los hay
if [ -n "$(git status --porcelain)" ]; then
    echo -e "${YELLOW}⚠${NC}  Hay cambios locales. Guardando en stash..."
    git stash
fi

# Obtener rama actual
CURRENT_BRANCH=$(git branch --show-current)
echo -e "   Rama actual: ${BLUE}$CURRENT_BRANCH${NC}"

# Pull desde repositorio
git pull origin $CURRENT_BRANCH

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓${NC} Código actualizado correctamente"
else
    echo -e "${RED}❌ Error al actualizar desde Git${NC}"
    exit 1
fi

# Restaurar archivos específicos del servidor (Git los puede haber eliminado)
if [ -f "backup.sh.server_backup" ]; then
    echo -e "   Restaurando backup.sh con credenciales del servidor..."
    mv backup.sh.server_backup backup.sh
elif [ ! -f "backup.sh" ] && [ -f "backup.sh.example" ]; then
    echo -e "${YELLOW}⚠${NC}  backup.sh no existe, creando desde plantilla..."
    cp backup.sh.example backup.sh
    echo -e "${YELLOW}⚠${NC}  ${RED}ACCIÓN REQUERIDA: Editar backup.sh con credenciales${NC}"
fi

if [ -f "passenger_wsgi.py.server_backup" ]; then
    echo -e "   Restaurando passenger_wsgi.py con rutas del servidor..."
    mv passenger_wsgi.py.server_backup passenger_wsgi.py
elif [ ! -f "passenger_wsgi.py" ] && [ -f "passenger_wsgi.py.example" ]; then
    echo -e "${YELLOW}⚠${NC}  passenger_wsgi.py no existe, creando desde plantilla..."
    cp passenger_wsgi.py.example passenger_wsgi.py
    echo -e "${YELLOW}⚠${NC}  ${RED}ACCIÓN REQUERIDA: Editar passenger_wsgi.py con rutas${NC}"
fi

echo -e "${GREEN}✓${NC} Archivos específicos del servidor preservados\n"

# ====================================================================
# 3. ACTIVAR ENTORNO VIRTUAL
# ====================================================================

echo -e "${YELLOW}[3/8]${NC} Activando entorno virtual..."

# Ruta del virtualenv en servidor cPanel
VENV_PATH="$HOME/virtualenv/__apps__/minerp/3.11/bin/activate"

if [ ! -f "$VENV_PATH" ]; then
    echo -e "${RED}❌ Error: No se encontró el entorno virtual en:${NC}"
    echo -e "${RED}   $VENV_PATH${NC}"
    echo -e "${YELLOW}   Ajusta la variable VENV_PATH en este script${NC}"
    exit 1
fi

source $VENV_PATH
echo -e "${GREEN}✓${NC} Entorno virtual activado\n"

# ====================================================================
# 4. INSTALAR/ACTUALIZAR DEPENDENCIAS
# ====================================================================

echo -e "${YELLOW}[4/8]${NC} Instalando/actualizando dependencias..."

pip install -r requirements.txt --quiet

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓${NC} Dependencias actualizadas\n"
else
    echo -e "${RED}❌ Error al instalar dependencias${NC}"
    exit 1
fi

# ====================================================================
# 5. APLICAR MIGRACIONES DE BASE DE DATOS
# ====================================================================

echo -e "${YELLOW}[5/8]${NC} Aplicando migraciones de base de datos..."

python manage.py migrate --settings=minerp.settings.production --noinput

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓${NC} Migraciones aplicadas correctamente\n"
else
    echo -e "${RED}❌ Error al aplicar migraciones${NC}"
    exit 1
fi

# ====================================================================
# 6. RECOLECTAR ARCHIVOS ESTÁTICOS
# ====================================================================

echo -e "${YELLOW}[6/8]${NC} Recolectando archivos estáticos..."

python manage.py collectstatic --settings=minerp.settings.production --noinput --clear

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓${NC} Archivos estáticos recolectados\n"
else
    echo -e "${RED}❌ Error al recolectar archivos estáticos${NC}"
    exit 1
fi

# ====================================================================
# 7. REINICIAR APLICACIÓN (Passenger)
# ====================================================================

echo -e "${YELLOW}[7/8]${NC} Reiniciando aplicación..."

# Crear directorio tmp si no existe
mkdir -p tmp

# Passenger detecta este cambio y reinicia la app
touch tmp/restart.txt

echo -e "${GREEN}✓${NC} Aplicación reiniciada\n"

# ====================================================================
# 8. VERIFICAR BACKUP.SH
# ====================================================================

echo -e "${YELLOW}[8/8]${NC} Verificando archivos de configuración..."

# Verificar backup.sh
if [ ! -f "backup.sh" ]; then
    echo -e "${YELLOW}⚠${NC}  backup.sh no encontrado en el servidor"
    if [ -f "backup.sh.example" ]; then
        echo -e "   ${BLUE}Acción requerida para backups:${NC}"
        echo -e "   1. cp backup.sh.example backup.sh"
        echo -e "   2. Completar credenciales en backup.sh"
        echo -e "   3. chmod +x backup.sh"
        echo -e "   4. Configurar cron job"
    fi
else
    echo -e "${GREEN}✓${NC} backup.sh configurado"
fi

# Verificar passenger_wsgi.py
if [ ! -f "passenger_wsgi.py" ]; then
    echo -e "${YELLOW}⚠${NC}  passenger_wsgi.py no encontrado en el servidor"
    if [ -f "passenger_wsgi.py.example" ]; then
        echo -e "   ${BLUE}Acción requerida para Passenger:${NC}"
        echo -e "   1. cp passenger_wsgi.py.example passenger_wsgi.py"
        echo -e "   2. Ajustar rutas del servidor en passenger_wsgi.py"
        echo -e "   3. Reiniciar app desde cPanel"
    fi
else
    echo -e "${GREEN}✓${NC} passenger_wsgi.py configurado"
fi

echo ""

# ====================================================================
# RESUMEN FINAL
# ====================================================================

echo -e "${BLUE}=====================================================================${NC}"
echo -e "${GREEN}  ✓ DEPLOYMENT COMPLETADO EXITOSAMENTE${NC}"
echo -e "${BLUE}=====================================================================${NC}\n"

echo -e "Pasos ejecutados:"
echo -e "  ${GREEN}✓${NC} Código actualizado desde Git"
echo -e "  ${GREEN}✓${NC} Dependencias instaladas"
echo -e "  ${GREEN}✓${NC} Migraciones aplicadas"
echo -e "  ${GREEN}✓${NC} Archivos estáticos recolectados"
echo -e "  ${GREEN}✓${NC} Aplicación reiniciada"

echo -e "\n${YELLOW}Próximos pasos:${NC}"
echo -e "  1. Verificar que la aplicación funcione: ${BLUE}https://your-domain.com/admin/${NC}"
echo -e "  2. Revisar logs si hay problemas: ${BLUE}~/logs/minerp.log${NC}"
echo -e "  3. Probar funcionalidades críticas en el admin\n"

# ====================================================================
# INFORMACIÓN ADICIONAL
# ====================================================================

echo -e "${BLUE}Información del deployment:${NC}"
echo -e "  Fecha: $(date '+%Y-%m-%d %H:%M:%S')"
echo -e "  Usuario: $(whoami)"
echo -e "  Rama: $CURRENT_BRANCH"
echo -e "  Commit: $(git log -1 --pretty=format:'%h - %s')\n"

echo -e "${GREEN}¡Deployment completado!${NC}\n"