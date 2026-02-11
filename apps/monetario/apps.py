"""
Configuración de la aplicación Monetario de MinERP
"""

from django.apps import AppConfig


class MonetarioConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.monetario'
    verbose_name = 'Sistema Monetario'

    def ready(self):
        # Importar signals si existen
        try:
            import apps.monetario.signals
        except ImportError:
            pass