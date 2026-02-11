"""
URLs del módulo Core: Landing, Selector de Empresa, Cambiar Empresa
"""
from django.urls import path
from apps.core.views import LandingPageView, seleccionar_empresa, cambiar_empresa, logout_view

app_name = 'core'

urlpatterns = [
    # Landing page (home)
    path('', LandingPageView.as_view(), name='landing'),

    # Logout personalizado (limpia empresa_id de sesión)
    path('logout/', logout_view, name='logout'),

    # Selector de empresa (cuando usuario tiene acceso a múltiples)
    path('seleccionar-empresa/', seleccionar_empresa, name='seleccionar_empresa'),

    # Cambiar empresa (re-checkout - redirige a selector)
    path('cambiar-empresa/', cambiar_empresa, name='cambiar_empresa'),
]
