"""
Choices (enumeraciones) para el módulo de Operación Minera
"""
from django.db import models


class TipoLabor(models.TextChoices):
    """Tipos de labor (punto de acceso a la mina)"""
    SOCAVON = 'SOCAVON', 'Socavón'
    RAMPA_ACCESO = 'RAMPA_ACCESO', 'Rampa de Acceso'
    PIQUE_ACCESO = 'PIQUE_ACCESO', 'Pique de Acceso'
    OTRO = 'OTRO', 'Otro'


class EstadoLabor(models.TextChoices):
    """Estados de una labor"""
    ACTIVA = 'ACTIVA', 'Activa'
    SUSPENDIDA = 'SUSPENDIDA', 'Suspendida'
    CERRADA = 'CERRADA', 'Cerrada'


class EstadoVeta(models.TextChoices):
    """Estados de una veta"""
    ACTIVA = 'ACTIVA', 'Activa'
    AGOTADA = 'AGOTADA', 'Agotada'
    SUSPENDIDA = 'SUSPENDIDA', 'Suspendida'
    EN_EXPLORACION = 'EN_EXPLORACION', 'En Exploración'


class TipoFrente(models.TextChoices):
    """Tipos de frente de trabajo según dirección de avance"""
    EN_FRENTE = 'EN_FRENTE', 'En Frente (Horizontal)'
    CHIMENEA = 'CHIMENEA', 'Chimenea (Vertical Arriba)'
    PIQUE = 'PIQUE', 'Pique (Vertical Abajo)'
    RAMPA = 'RAMPA', 'Rampa (Diagonal)'
    CRUCERO = 'CRUCERO', 'Crucero (Material Estéril)'


class EstadoFrente(models.TextChoices):
    """Estados de un frente de trabajo"""
    ACTIVO = 'ACTIVO', 'Activo'
    SUSPENDIDO = 'SUSPENDIDO', 'Suspendido'
    CERRADO = 'CERRADO', 'Cerrado'
    INACTIVO_TEMPORAL = 'INACTIVO_TEMPORAL', 'Inactivo Temporal'


class TipoSupervision(models.TextChoices):
    """Tipos de supervisión en frente"""
    PRINCIPAL = 'PRINCIPAL', 'Principal'
    ASISTENTE = 'ASISTENTE', 'Asistente'
    EVENTUAL = 'EVENTUAL', 'Eventual'


class TurnoTrabajo(models.TextChoices):
    """Turnos de trabajo"""
    DIA = 'DIA', 'Día'
    NOCHE = 'NOCHE', 'Noche'
    DESCANSO = 'DESCANSO', 'Descanso'


class TipoIntegranteCuadrilla(models.TextChoices):
    """Tipos de integrante en una cuadrilla"""
    PERFORISTA = 'PERFORISTA', 'Perforista'
    AYUDANTE = 'AYUDANTE', 'Ayudante de Perforista'
    PEON_1 = 'PEON_1', 'Peón 1'
    PEON_2 = 'PEON_2', 'Peón 2'
    EXTRA = 'EXTRA', 'Trabajador Extra'


class MotivoSalidaCuadrilla(models.TextChoices):
    """Motivos de salida de un trabajador de la cuadrilla"""
    DESPIDO = 'DESPIDO', 'Despido'
    EVENTO_LABORAL = 'EVENTO_LABORAL', 'Evento Laboral'
    ROTACION = 'ROTACION', 'Rotación'
    RENUNCIA = 'RENUNCIA', 'Renuncia'
    ACCIDENTE = 'ACCIDENTE', 'Accidente'
    OTRO = 'OTRO', 'Otro'


class EstadoCalendarioCuadrilla(models.TextChoices):
    """Estados en el calendario de cuadrilla"""
    TRABAJANDO = 'TRABAJANDO', 'Trabajando'
    DESCANSO = 'DESCANSO', 'Descanso'
    REEMPLAZO = 'REEMPLAZO', 'En Reemplazo'
    EVENTO_LABORAL = 'EVENTO_LABORAL', 'Evento Laboral'


class TipoMaquina(models.TextChoices):
    """Tipos de maquinaria"""
    PERFORADORA = 'PERFORADORA', 'Perforadora'
    LOCOMOTORA = 'LOCOMOTORA', 'Locomotora'
    WINCHE = 'WINCHE', 'Winche'
    VENTILADOR = 'VENTILADOR', 'Ventilador'
    COMPRESOR = 'COMPRESOR', 'Compresor'
    BOMBA = 'BOMBA', 'Bomba de Agua'
    OTRO = 'OTRO', 'Otro'


class EstadoMaquina(models.TextChoices):
    """Estados de maquinaria"""
    OPERATIVA = 'OPERATIVA', 'Operativa'
    MANTENIMIENTO = 'MANTENIMIENTO', 'En Mantenimiento'
    AVERIADA = 'AVERIADA', 'Averiada'
    BAJA = 'BAJA', 'Baja'


class PeriodoMeta(models.TextChoices):
    """Periodos para metas de producción"""
    DIARIA = 'DIARIA', 'Diaria'
    SEMANAL = 'SEMANAL', 'Semanal'
    MENSUAL = 'MENSUAL', 'Mensual'
    TRIMESTRAL = 'TRIMESTRAL', 'Trimestral'
    ANUAL = 'ANUAL', 'Anual'


# FASE 9: Sistema de Alertas
class TipoAlerta(models.TextChoices):
    """Tipos de alertas del sistema"""
    CUADRILLA_INCOMPLETA = 'CUADRILLA_INCOMPLETA', 'Cuadrilla Incompleta'
    FRENTE_SIN_SUPERVISOR = 'FRENTE_SIN_SUPERVISOR', 'Frente sin Supervisor'
    ROTACION_TURNO_PENDIENTE = 'ROTACION_TURNO_PENDIENTE', 'Rotación de Turno Pendiente'
    OPERACION_SIN_REGISTRAR = 'OPERACION_SIN_REGISTRAR', 'Operación sin Registrar'
    INCIDENTE_REPORTADO = 'INCIDENTE_REPORTADO', 'Incidente Reportado'
    MAQUINARIA_AVERIADA = 'MAQUINARIA_AVERIADA', 'Maquinaria Averiada'
    PRODUCCION_BAJA = 'PRODUCCION_BAJA', 'Producción por Debajo del Promedio'
    TRABAJADOR_SIN_CUADRILLA = 'TRABAJADOR_SIN_CUADRILLA', 'Trabajador sin Cuadrilla Asignada'
    OTRA = 'OTRA', 'Otra Alerta'


class PrioridadAlerta(models.TextChoices):
    """Prioridades de alerta"""
    BAJA = 'BAJA', 'Baja'
    MEDIA = 'MEDIA', 'Media'
    ALTA = 'ALTA', 'Alta'
    CRITICA = 'CRITICA', 'Crítica'


class EstadoAlerta(models.TextChoices):
    """Estados de una alerta"""
    PENDIENTE = 'PENDIENTE', 'Pendiente'
    EN_REVISION = 'EN_REVISION', 'En Revisión'
    RESUELTA = 'RESUELTA', 'Resuelta'
    DESCARTADA = 'DESCARTADA', 'Descartada'
