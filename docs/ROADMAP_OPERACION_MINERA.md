# Roadmap - Módulo Operación Minera

**Última actualización**: 25-10-2025
**Estado actual**: ✅ Fases 1-10 COMPLETADAS

---

## 📋 Fases Completadas (1-10)

### ✅ Fase 1: Modelos Base
- Labor (punto de acceso a la mina)
- FrenteTrabajo (jerarquía recursiva)
- Veta (estructura geológica)

### ✅ Fase 2: Cuadrillas y Maquinaria
- Cuadrilla (equipo de 4 trabajadores)
- HistorialIntegrantesCuadrilla
- HistorialTurnoCuadrilla
- CalendarioCuadrilla
- SupervisorFrenteTrabajo

### ✅ Fase 3: Operación Diaria
- OperacionDiaria (registro completo de producción)
- Avance, toneladas, leyes minerales
- Maquinaria utilizada
- Incidentes

### ✅ Fase 4: Dashboard con KPIs
- Dashboard principal con Chart.js 4.4.0
- 5 gráficos interactivos
- KPIs de producción (hoy/semanal/mensual)
- 4 dashboards especializados (operaciones, cuadrillas, frentes, vetas)

### ✅ Fase 5: Reportes Profesionales
- PDF con ReportLab (producción diaria y mensual)
- Export Excel con django-import-export
- Formateo profesional con tablas y estilos

### ✅ Fase 6: Timeline y Calendario
- FullCalendar.js 6.1.10
- Timeline de asignaciones cuadrilla-frente
- Calendario de operaciones diarias
- API endpoints JSON para carga dinámica

### ✅ Fase 7: Árbol Jerárquico
- JSTree 3.3.16 con búsqueda en tiempo real
- Visualización Labor → Frentes → Sub-frentes
- Iconos Font Awesome 6.5.1 por tipo
- Estados coloreados

### ✅ Fase 8: Integración con Personal y Finanzas
- integration.py con 5 funciones helper
- obtener_cuadrilla_actual_trabajador()
- obtener_produccion_trabajador()
- calcular_valor_produccion_operacion()
- obtener_estadisticas_cuadrilla_completas()
- sincronizar_trabajador_con_cuadrilla()

### ✅ Fase 9: Sistema de Alertas y Notificaciones
- Modelo Alerta con 9 tipos
- 4 niveles de prioridad (CRITICA, ALTA, MEDIA, BAJA)
- Signals automáticos para detección
- Centro de notificaciones centralizado
- Auto-descarte cuando se resuelve condición

### ✅ Fase 10: Validaciones y Mejoras UX
- Optimizaciones de queries (select_related, prefetch_related)
- Índices DB para búsquedas rápidas
- Properties calculadas
- Límites de resultados para performance

---

## 📅 Fases Opcionales/Expansiones (11-13)

Estas fases fueron definidas como **opcionales** y pueden implementarse según las necesidades del negocio:

### 📦 Fase 11: Gestión Avanzada de Maquinaria

**Objetivo**: Sistema completo de mantenimiento y disponibilidad de equipos

**Componentes**:
- **Modelo Maquinaria** (ya existe, expandir):
  - Código único
  - Tipo (PERFORADORA, LOCOMOTORA, WINCHE, VENTILADOR, COMPRESOR, BOMBA)
  - Estado (OPERATIVA, MANTENIMIENTO, AVERIADA, BAJA)
  - Horas de uso acumuladas
  - Ubicación actual (frente asignado)

- **Modelo MantenimientoMaquinaria**:
  - Tipo de mantenimiento (PREVENTIVO, CORRECTIVO, EMERGENCIA)
  - Fecha programada vs fecha real
  - Repuestos utilizados
  - Costo del mantenimiento
  - Técnico responsable
  - Observaciones

- **Dashboard de Maquinaria**:
  - Estado de toda la flota
  - Alertas de mantenimiento próximo
  - Horas de uso por equipo
  - Disponibilidad por tipo
  - Costos de mantenimiento

- **Alertas adicionales**:
  - Mantenimiento preventivo próximo (5 días antes)
  - Maquinaria averiada sin atención
  - Equipo excediendo horas de uso recomendadas

**Prioridad**: MEDIA
**Esfuerzo estimado**: 3-4 días

---

### 🎯 Fase 12: Metas y Presupuestos de Producción

**Objetivo**: Planificación y seguimiento de objetivos de producción

**Componentes**:
- **Modelo MetaProduccion**:
  - Período (DIARIA, SEMANAL, MENSUAL, TRIMESTRAL, ANUAL)
  - Tipo de meta (MINERAL, DESMONTE, AVANCE)
  - Valor objetivo
  - Fecha inicio / fin
  - Ámbito (TODA_OPERACION, POR_LABOR, POR_FRENTE, POR_VETA, POR_CUADRILLA)
  - Entidad relacionada (opcional)

- **Seguimiento de Cumplimiento**:
  - % de avance hacia meta
  - Tendencia (ON_TRACK, AT_RISK, DELAYED, EXCEEDED)
  - Días restantes
  - Producción diaria requerida para cumplir

- **Dashboard de Metas**:
  - Barras de progreso por meta activa
  - Alertas de metas en riesgo
  - Comparativo meta vs real
  - Proyección de cumplimiento

- **Reportes**:
  - Reporte mensual de cumplimiento de metas
  - Análisis de variaciones
  - Recomendaciones automáticas

**Prioridad**: ALTA (importante para planificación)
**Esfuerzo estimado**: 4-5 días

---

### 🔬 Fase 13: Análisis Geológico Avanzado

**Objetivo**: Gestión detallada de datos geológicos y mineralógicos

**Componentes**:
- **Modelo MuestraGeologica**:
  - Código de muestra
  - Fecha y hora de toma
  - Cuadrilla que tomó la muestra
  - Frente / Veta / Coordenadas
  - Tipo de muestra (CHIP, CANAL, CORE)
  - Longitud de muestra
  - Observaciones de campo

- **Modelo AnalisisLaboratorio**:
  - Muestra relacionada
  - Laboratorio (nombre, certificación)
  - Fecha envío / recepción / resultado
  - Leyes obtenidas (oro, plata, cobre, plomo, zinc, otros)
  - Certificado PDF adjunto
  - Costo del análisis

- **Modelo BloqueMineralizado**:
  - Código de bloque
  - Veta relacionada
  - Coordenadas 3D (desde X/Y/Z hasta X/Y/Z)
  - Tonelaje estimado
  - Leyes promedio
  - Categoría de recurso (MEDIDO, INDICADO, INFERIDO)
  - Estado (VIRGEN, EN_EXPLOTACION, AGOTADO)

- **Visualizaciones**:
  - Mapa de calor de leyes por veta
  - Evolución de leyes en el tiempo
  - Correlación veta-producción-leyes
  - Estimación de recursos remanentes

- **Integración con Operación Diaria**:
  - Comparar leyes de análisis vs leyes de producción
  - Alertas de discrepancia significativa
  - Actualización automática de estimaciones

**Prioridad**: MEDIA-BAJA (nice to have)
**Esfuerzo estimado**: 5-7 días

---

## 🔄 Integraciones Futuras Sugeridas

### Con Módulo Personal
- [x] ✅ Cuadrilla actual del trabajador (FASE 8 IMPLEMENTADA)
- [x] ✅ Estadísticas de producción por trabajador (FASE 8 IMPLEMENTADA)
- [ ] Bonos por producción (vincular con sistema de pagos)
- [ ] Evaluación de desempeño basada en producción
- [ ] Rotación automática de roles dentro de cuadrilla

### Con Módulo Finanzas
- [x] ✅ Cálculo de valor de producción (FASE 8 IMPLEMENTADA)
- [ ] Costo por tonelada extraída
- [ ] Rentabilidad por veta
- [ ] Presupuesto de operación vs real
- [ ] Integrar costos de maquinaria y mantenimiento

### Con Módulo Almacén (futuro)
- [ ] Consumo de explosivos por operación
- [ ] Requerimientos de insumos por frente
- [ ] Stock crítico de repuestos para maquinaria
- [ ] Control de EPP por cuadrilla

### Con Módulo Inventario (futuro)
- [ ] Asignación de herramientas a cuadrillas
- [ ] Tracking de ubicación de activos
- [ ] Mantenimiento de infraestructura (rieles, cables, tuberías)

---

## 📊 Métricas y KPIs Adicionales Sugeridos

### Eficiencia Operacional
- Toneladas por metro de avance
- Costo por metro de avance
- Rendimiento TN/trabajador/día
- Tiempo muerto por mantenimiento

### Seguridad
- Días sin incidentes
- Incidentes por 1000 horas trabajadas
- Tiempo promedio de respuesta a incidentes
- Cumplimiento de protocolos de seguridad

### Calidad
- Dilución (% de desmonte en mineral)
- Recuperación metalúrgica estimada
- Variabilidad de leyes
- Precisión de estimaciones vs real

### Recursos Humanos
- Rotación de personal en cuadrillas
- Ausentismo por cuadrilla
- Productividad por antigüedad
- Distribución de carga de trabajo

---

## 🎯 Prioridades Recomendadas

### Corto Plazo (1-2 meses)
1. **Testing exhaustivo de Fases 1-10** ✅ EN PROCESO
2. Correcciones y ajustes según feedback del usuario
3. Capacitación del personal en el uso del sistema

### Mediano Plazo (3-6 meses)
1. **Fase 12**: Metas y Presupuestos (ALTA prioridad para planificación)
2. **Fase 11**: Gestión de Maquinaria (si hay problemas con mantenimiento)
3. Integración profunda con Finanzas (bonos, costos)

### Largo Plazo (6-12 meses)
1. **Fase 13**: Análisis Geológico (si hay necesidad de geólogos)
2. Módulo Almacén (control de explosivos e insumos)
3. Dashboard ejecutivo con BI avanzado

---

## 📝 Notas Importantes

### Consideraciones Técnicas
- Todas las fases adicionales deben mantener la arquitectura actual
- Usar signals para integraciones automáticas
- Mantener optimizaciones de queries (select_related, prefetch_related)
- Documentar en CLAUDE.md cada nueva fase

### Consideraciones de Negocio
- Consultar con Demo Mining Corp antes de implementar fases opcionales
- Priorizar según pain points reales del negocio
- Considerar capacitación necesaria para cada fase

### Consideraciones de Datos
- Migrar datos existentes antes de implementar nuevas fases
- Hacer backups antes de cambios estructurales
- Validar datos históricos después de cada migración

---

**Documento creado**: 25-10-2025
**Última revisión**: 25-10-2025
**Responsable**: José María Núñez
**Estado**: Fases 1-10 completadas, Fases 11-13 en planificación
