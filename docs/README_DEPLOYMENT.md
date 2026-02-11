# 📦 Archivos de Deployment - MinERP

Este directorio contiene todos los archivos necesarios para desplegar MinERP a producción en cPanel.

---

## 📋 ARCHIVOS INCLUIDOS

### 📘 Documentación

| Archivo | Descripción | Cuándo usar |
|---------|-------------|-------------|
| [DEPLOYMENT.md](DEPLOYMENT.md) | **Guía completa paso a paso** | Primera vez desplegando o troubleshooting detallado |
| [SECURITY_CHECKLIST.md](SECURITY_CHECKLIST.md) | **Checklist de seguridad imprimible** | Antes de cada deployment (especialmente el primero) |
| [QUICK_REFERENCE.md](QUICK_REFERENCE.md) | **Referencia rápida de comandos** | Operaciones diarias, soluciones rápidas |
| [CLAUDE.md](CLAUDE.md) | **Contexto del proyecto para Claude** | Referencia de arquitectura y reglas |

### 🔧 Scripts Automatizados

| Archivo | Descripción | Uso |
|---------|-------------|-----|
| [deploy.sh](deploy.sh) | **Script de deployment automático** | `bash deploy.sh` en servidor |
| [backup.sh](backup.sh) | **Script de backup automático** | Configurar en cron o ejecutar manualmente |
| [passenger_wsgi.py](passenger_wsgi.py) | **Archivo WSGI para cPanel** | cPanel lo usa automáticamente |

### ⚙️ Configuración

| Archivo | Descripción | Uso |
|---------|-------------|-----|
| [.env.example](.env.example) | **Plantilla de variables de entorno** | Copiar a `.env` y completar valores |
| [requirements.txt](requirements.txt) | **Dependencias de producción** | `pip install -r requirements.txt` |

---

## 🚀 INICIO RÁPIDO

### Para el PRIMER deployment:

1. **Leer primero**: [DEPLOYMENT.md](DEPLOYMENT.md)
2. **Completar**: [SECURITY_CHECKLIST.md](SECURITY_CHECKLIST.md)
3. **Seguir todos los pasos** de la guía

### Para actualizaciones:

1. **Método rápido**: `bash deploy.sh` en servidor
2. **Referencia**: [QUICK_REFERENCE.md](QUICK_REFERENCE.md)

---

## 📊 RESPUESTAS A TUS PREGUNTAS

### 1. ¿Cómo desplegar en cPanel?

✅ **Respuesta**: Ver [DEPLOYMENT.md](DEPLOYMENT.md) - Sección "Deployment Inicial"

**Resumen**:
- cPanel tiene soporte nativo para Python
- Se usa "Setup Python App" en cPanel
- El archivo `passenger_wsgi.py` maneja la conexión
- Script `deploy.sh` automatiza actualizaciones futuras

### 2. ¿Cómo hacer actualizaciones?

✅ **Respuesta**: Ver [DEPLOYMENT.md](DEPLOYMENT.md) - Sección "Actualizaciones Posteriores"

**Tres métodos disponibles**:
- **Git** (recomendado): `git pull` + migrations + reinicio
- **Automático**: `bash deploy.sh` (hace todo)
- **Manual**: Subir archivos por FTP (solo para emergencias)

### 3. ¿Qué configurar para seguridad?

✅ **Respuesta**: Ver [SECURITY_CHECKLIST.md](SECURITY_CHECKLIST.md)

**Crítico antes de subir**:
- [ ] DEBUG=False
- [ ] SECRET_KEY única
- [ ] ALLOWED_HOSTS con dominio real
- [ ] SSL/HTTPS activado
- [ ] Archivos sensibles protegidos
- [ ] Contraseñas fuertes

### 4. ¿Cómo testear con datos de producción?

✅ **Respuesta**: Ver [DEPLOYMENT.md](DEPLOYMENT.md) - Sección "Estrategia de Testing"

**Proceso**:
1. Descargar dump de BD producción
2. Crear BD local MySQL
3. Importar datos
4. Usar `.env.staging` para conectar
5. Probar cambios localmente sin afectar producción
6. Subir cuando estés seguro

---

## 🎯 FLUJO DE TRABAJO RECOMENDADO

```
┌─────────────────────────────────────────────────────────────┐
│                    DESARROLLO LOCAL                          │
│  - Usar SQLite para desarrollo rápido                       │
│  - Hacer commits frecuentes                                 │
│  - Probar funcionalidades básicas                           │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              TESTING CON DATOS REALES (LOCAL)                │
│  - Descargar backup de producción                           │
│  - Probar con .env.staging                                  │
│  - Verificar cálculos y migraciones                         │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                   PUSH A REPOSITORIO                         │
│  git add .                                                   │
│  git commit -m "Descripción del cambio"                     │
│  git push origin main                                        │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              DEPLOYMENT EN PRODUCCIÓN                        │
│  ssh usuario@servidor                                        │
│  cd ~/minerp                                                 │
│  bash deploy.sh                                              │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                    VERIFICACIÓN                              │
│  - Probar en navegador                                       │
│  - Revisar logs: tail -50 ~/logs/minerp.log                 │
│  - Pruebas funcionales básicas                              │
└─────────────────────────────────────────────────────────────┘
```

---

## ⏱️ TIEMPOS ESTIMADOS

| Actividad | Primera vez | Actualizaciones |
|-----------|-------------|-----------------|
| **Setup inicial completo** | 2-3 horas | - |
| **Deployment básico** | 30 min | 5 min |
| **Deployment con testing** | 1 hora | 15 min |
| **Backup manual** | 5 min | 5 min |
| **Rollback** | - | 10 min |

---

## 📞 SOPORTE

### Si tienes problemas:

1. **Primero**: Revisar [DEPLOYMENT.md](DEPLOYMENT.md) sección "Troubleshooting"
2. **Logs**: `tail -100 ~/logs/minerp.log`
3. **Comando rápido**: Ver [QUICK_REFERENCE.md](QUICK_REFERENCE.md)
4. **Si persiste**: Contactar desarrollador

### Contacto

**Desarrollador**: José María Núñez
**Proyecto**: MinERP v1.0
**Cliente**: Demo Mining Corp S.A.C.

---

## 🔒 IMPORTANTE: SEGURIDAD

### NUNCA subir a Git:

- ❌ `.env` (contiene secretos)
- ❌ `db.sqlite3` (datos sensibles)
- ❌ `media/` y `private_media/` (archivos de usuarios)
- ❌ `*.log` (pueden contener información sensible)

### SIEMPRE en Git:

- ✅ `.env.example` (plantilla sin valores reales)
- ✅ `requirements.txt` (dependencias)
- ✅ Scripts `.sh` (deploy, backup)
- ✅ Código fuente Python
- ✅ Documentación `.md`

---

## 📚 ORDEN DE LECTURA RECOMENDADO

### Para primera vez:

1. 📖 **README_DEPLOYMENT.md** (este archivo) - Visión general
2. 📘 **DEPLOYMENT.md** - Guía completa paso a paso
3. ☑️ **SECURITY_CHECKLIST.md** - Ir marcando mientras despliegas
4. ⚡ **QUICK_REFERENCE.md** - Guardar para referencia futura

### Para operación diaria:

1. ⚡ **QUICK_REFERENCE.md** - Comandos más usados
2. 📘 **DEPLOYMENT.md** - Solo sección "Actualizaciones" o "Troubleshooting"

---

## ✅ CHECKLIST ULTRA-RÁPIDO

**Antes del PRIMER deployment**:
- [ ] Leer DEPLOYMENT.md completo
- [ ] Completar SECURITY_CHECKLIST.md
- [ ] Crear BD MySQL en cPanel
- [ ] Configurar Python App en cPanel
- [ ] Crear .env en servidor
- [ ] Ejecutar todos los pasos de DEPLOYMENT.md

**Para ACTUALIZACIONES**:
- [ ] Probar localmente
- [ ] Hacer commit y push
- [ ] ssh al servidor
- [ ] `bash deploy.sh`
- [ ] Verificar que funciona

**EMERGENCIAS**:
- [ ] Ver QUICK_REFERENCE.md sección "Emergencias"
- [ ] Revisar logs
- [ ] Rollback si es necesario

---

## 🎉 ¡TODO LISTO PARA PRODUCCIÓN!

Tienes **todo lo necesario** para:
- ✅ Desplegar por primera vez
- ✅ Hacer actualizaciones seguras
- ✅ Probar con datos reales
- ✅ Resolver problemas comunes
- ✅ Mantener backups automáticos

**¡Éxito con tu deployment!** 🚀

---

**Última actualización**: Octubre 2025
**Versión MinERP**: 1.0
**Django**: 5.2.6
**Python**: 3.11+