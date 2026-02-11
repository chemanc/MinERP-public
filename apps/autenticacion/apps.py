"""
Configuracion de la aplicacion Autenticacion de MinERP
"""

from django.apps import AppConfig


class AutenticacionConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.autenticacion'
    verbose_name = 'Autenticacion y Permisos'

    def ready(self):
        # 1. Importar signals
        import apps.autenticacion.signals

        # 2. Reemplazar admin.site con minerp_admin_site
        # Todos los modelos se registran directamente en minerp_admin_site
        # desde sus respectivos archivos admin.py
        from django.contrib import admin
        from django.contrib.admin import sites
        from apps.autenticacion.admin_site import minerp_admin_site

        admin.site = minerp_admin_site
        sites.site = minerp_admin_site
