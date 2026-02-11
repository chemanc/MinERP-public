from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.core'
    verbose_name = 'Core (Multi-Tenant)'

    def ready(self):
        """Importar signals cuando la app está lista"""
        import apps.core.signals  # noqa
