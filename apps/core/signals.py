"""
Signals del módulo Core - Multi-Tenant

Gestión de sesiones y empresa_id durante el ciclo de vida del usuario.
"""
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver


@receiver(user_logged_in)
def limpiar_empresa_en_login(sender, request, user, **kwargs):
    """
    Al hacer login, limpiar empresa_id de sesión para forzar checkout.

    Esto asegura que:
    1. Usuarios normales SIEMPRE pasen por selector de empresa
    2. Superadmin también debe hacer checkout (puede elegir "Todas")
    3. Previene reutilizar empresa de sesiones antiguas

    El middleware EmpresaMiddleware detectará que no hay empresa_id
    y redirigirá automáticamente a /seleccionar-empresa/
    """
    if 'empresa_id' in request.session:
        del request.session['empresa_id']


@receiver(user_logged_out)
def limpiar_empresa_en_logout(sender, request, user, **kwargs):
    """
    Al hacer logout, limpiar empresa_id de sesión.

    Limpieza adicional al logout para mantener sesión limpia.
    """
    if request and 'empresa_id' in request.session:
        del request.session['empresa_id']
