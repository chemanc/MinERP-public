"""
Middleware Multi-Tenant para inyectar empresa_actual en request

Este middleware:
1. Detecta si el usuario es superuser
2. Obtiene empresa_id de la sesión
3. Inyecta empresa_actual en request para acceso global
4. Redirige a selector si no tiene empresa seleccionada
"""
from django.shortcuts import redirect
from django.urls import reverse


class EmpresaMiddleware:
    """
    Middleware que inyecta empresa_actual en request desde la sesión.

    Lógica de acceso:
    1. Superuser (is_superuser=True):
       - request.es_superuser = True
       - Acceso TOTAL a todas las empresas sin restricciones
       - Puede trabajar SIN empresa (modo "Todas las empresas")

    2. Usuario normal (is_superuser=False):
       - request.es_superuser = False
       - Solo ve datos de su empresa_actual
       - empresa_actual debe tener AccesoEmpresa válido

    3. Sin empresa_actual:
       - Redirect a selector de empresa (excepto en paths específicos)
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Inicializar atributos de empresa
        request.es_superuser = False
        request.empresa_actual = None

        # Usuario autenticado
        if request.user.is_authenticated:
            # Importar modelos aquí para evitar importación circular
            from apps.core.models import Empresa, AccesoEmpresa

            # Flag de superuser
            request.es_superuser = request.user.is_superuser

            # Obtener empresa_id de la sesión (puede ser ID numérico o 'todas')
            empresa_id = request.session.get('empresa_id')

            if empresa_id:
                # Caso especial: Superadmin con "todas las empresas"
                if empresa_id == 'todas' and request.es_superuser:
                    # Superadmin en modo "Ver todas"
                    request.empresa_actual = None  # None indica "todas"
                else:
                    # Empresa específica (ID numérico)
                    try:
                        empresa = Empresa.objects.get(id=empresa_id, activa=True)

                        # Validar acceso para usuarios normales
                        if not request.es_superuser:
                            tiene_acceso = AccesoEmpresa.objects.filter(
                                usuario=request.user,
                                empresa=empresa,
                                activo=True
                            ).exists()

                            if not tiene_acceso:
                                # Usuario perdió acceso, limpiar sesión
                                del request.session['empresa_id']
                                empresa = None

                        request.empresa_actual = empresa

                    except Empresa.DoesNotExist:
                        # Empresa ya no existe o fue desactivada
                        del request.session['empresa_id']

            # Paths que no requieren empresa_actual
            paths_sin_empresa = [
                '/seleccionar-empresa/',
                '/logout/',
                '/cambiar-empresa/',
                '/admin/jsi18n/',  # JavaScript i18n
                '/static/',
                '/media/',
                '/accounts/login/',
                '/accounts/logout/',
                '/',  # Landing page
            ]

            # Verificar si está en path que requiere checkout
            requiere_checkout = (
                request.path.startswith('/admin/') and
                not any(request.path.startswith(path) for path in paths_sin_empresa)
            )

            # CRÍTICO: TODOS (incluso superadmin) deben hacer checkout
            # Si está en admin y NO tiene checkout, redirigir a selector
            if requiere_checkout and not request.session.get('empresa_id'):
                # Evitar loop de redirect
                if not request.path.startswith('/seleccionar-empresa'):
                    return redirect('core:seleccionar_empresa')

        return self.get_response(request)
