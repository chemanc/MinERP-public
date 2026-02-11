from django.apps import AppConfig


class FinanzasConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.finanzas'
    verbose_name = 'Gestión Financiera'

    def ready(self):
        import apps.finanzas.signals
