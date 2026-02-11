"""
Context processors para el módulo Core
"""
from apps.core.models import Empresa, AccesoEmpresa


def empresa_context(request):
    """
    Agrega contexto de empresa activa y empresas disponibles.

    - Si es superadmin: Puede ver todas las empresas o filtrar por una
    - Si es usuario regular: Solo ve las empresas a las que tiene acceso
    """
    context = {
        'empresa_activa': None,
        'empresas_disponibles': [],
    }

    if not request.user.is_authenticated:
        return context

    # Obtener empresa_id del query param o session
    empresa_id_param = request.GET.get('empresa_id')
    empresa_id_session = request.session.get('empresa_id')

    if empresa_id_param:
        # Guardar en sesión
        if empresa_id_param == 'todas':
            request.session['empresa_id'] = None
        else:
            try:
                empresa_id = int(empresa_id_param)
                # Verificar que el usuario tenga acceso
                if request.user.is_superuser or AccesoEmpresa.objects.filter(
                    usuario=request.user,
                    empresa_id=empresa_id,
                    activo=True
                ).exists():
                    request.session['empresa_id'] = empresa_id
            except (ValueError, TypeError):
                pass

    # Obtener empresa activa
    empresa_id = request.session.get('empresa_id')
    if empresa_id:
        # Caso especial: "todas" para superadmin
        if empresa_id == 'todas':
            context['empresa_activa'] = None  # None indica "todas las empresas"
        else:
            # Empresa específica (ID numérico)
            try:
                context['empresa_activa'] = Empresa.objects.get(id=empresa_id, activa=True)
            except Empresa.DoesNotExist:
                request.session['empresa_id'] = None

    # Obtener empresas disponibles
    if request.user.is_superuser:
        # Superadmin ve todas las empresas activas
        context['empresas_disponibles'] = Empresa.objects.filter(activa=True).order_by('nombre_comercial')
    else:
        # Usuario regular solo ve sus empresas asignadas
        accesos = AccesoEmpresa.objects.filter(
            usuario=request.user,
            activo=True,
            empresa__activa=True
        ).select_related('empresa')
        context['empresas_disponibles'] = [acceso.empresa for acceso in accesos]

    return context
