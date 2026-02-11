"""
Configuración de la aplicación Operación Minera
"""
from django.apps import AppConfig


class OperacionMineraConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.operacion_minera'
    verbose_name = 'Operación Minera'

    def ready(self):
        """Importar signals cuando la app esté lista"""
        import apps.operacion_minera.signals
        import apps.operacion_minera.signals_alertas  # FASE 9
