from django.apps import AppConfig


class PersonalConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.personal'
    verbose_name = 'Gestión de Personal'

    def ready(self):
        """
        Importar signals automáticamente cuando la aplicación esté lista.
        Esto garantiza que los signals se registren y funcionen correctamente.
        """
        import apps.personal.signals
