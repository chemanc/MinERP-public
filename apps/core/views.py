"""
Vistas de Core: Landing Page, Checkout de Empresa, Cambiar Empresa

LÓGICA CRÍTICA DE CHECKOUT:
- Todo el sistema gira alrededor del checkout de empresa
- La empresa seleccionada determina TODOS los inserts en BD
- Superadmin tiene opción "Todas las empresas"
- Usuario con 1 empresa: checkout automático
- Usuario con múltiples: selector manual
- >10 empresas: mostrar buscador
"""
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout as auth_logout
from django.views.generic import TemplateView
from django.contrib import messages
from django.http import JsonResponse
from apps.core.models import Empresa, AccesoEmpresa


class LandingPageView(TemplateView):
    """
    Landing page básica del sistema MinERP.

    Muestra:
    - Hero section con descripción del sistema
    - Features principales (Dashboard, Personal, Finanzas)
    - CTA para ingresar al sistema
    """
    template_name = 'core/landing.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'MinERP - Sistema de Gestión para Empresas Mineras'
        return context


def logout_view(request):
    """
    Vista personalizada de logout que limpia el checkout de empresa.

    Al cerrar sesión, elimina empresa_id de la sesión para forzar
    al usuario a hacer checkout nuevamente al iniciar sesión.
    """
    # Limpiar checkout activo de la sesión
    if 'empresa_id' in request.session:
        del request.session['empresa_id']

    # Logout estándar de Django
    auth_logout(request)
    messages.success(request, 'Sesión cerrada correctamente')
    return redirect('/')


@login_required
def seleccionar_empresa(request):
    """
    Vista CRÍTICA para CHECKOUT de empresa.

    TODO EL SISTEMA GIRA ALREDEDOR DEL CHECKOUT.
    La empresa seleccionada aquí determina TODOS los inserts en la BD.

    LÓGICA DE CHECKOUT (según especificaciones):

    1. SUPERADMIN:
       - Ve TODAS las empresas activas
       - Tiene opción especial "TODAS LAS EMPRESAS" (empresa_id='todas')
       - Si >10 empresas: mostrar buscador
       - NO va directo al dashboard (debe hacer checkout explícito)

    2. Usuario normal con 1 empresa:
       - Auto-checkout a esa empresa
       - Ir directo al dashboard

    3. Usuario normal con múltiples empresas:
       - Mostrar selector para hacer checkout
       - Si >10 empresas: mostrar buscador
       - Usuario DEBE hacer checkout explícito

    4. Usuario sin empresas:
       - Mostrar página de error

    POST: Realizar CHECKOUT (guardar empresa_id en sesión)
    """
    # Obtener empresas disponibles según tipo de usuario
    if request.user.is_superuser:
        # Superadmin ve TODAS las empresas activas
        empresas = list(Empresa.objects.filter(activa=True).order_by('nombre_comercial'))
    else:
        # Usuario normal ve solo sus empresas asignadas
        accesos = AccesoEmpresa.objects.filter(
            usuario=request.user,
            activo=True,
            empresa__activa=True
        ).select_related('empresa').order_by('empresa__nombre_comercial')
        empresas = [acceso.empresa for acceso in accesos]

    # POST: Usuario está realizando CHECKOUT en una empresa
    if request.method == 'POST':
        empresa_id = request.POST.get('empresa_id')

        # Obtener página de retorno (si existe)
        next_url = request.POST.get('next') or request.GET.get('next') or 'admin:index'

        # Caso especial: Superadmin selecciona "TODAS LAS EMPRESAS"
        if empresa_id == 'todas' and request.user.is_superuser:
            request.session['empresa_id'] = 'todas'
            messages.success(request, '✓ Checkout: Todas las empresas (Modo Superadmin)')
            return redirect(next_url)

        # Validar acceso a empresa específica
        if request.user.is_superuser:
            # Superadmin puede hacer checkout en cualquier empresa activa
            empresa = Empresa.objects.filter(id=empresa_id, activa=True).first()
        else:
            # Usuario normal solo puede hacer checkout en sus empresas asignadas
            empresa_ids = [e.id for e in empresas]
            empresa = Empresa.objects.filter(id=empresa_id, id__in=empresa_ids).first()

        if empresa:
            # ✓ CHECKOUT EXITOSO: Guardar en sesión
            request.session['empresa_id'] = empresa.id
            messages.success(
                request,
                f'✓ Checkout exitoso: {empresa.nombre_comercial}'
            )
            return redirect(next_url)
        else:
            messages.error(request, '✗ No tienes acceso a esa empresa')

    # GET: Determinar qué mostrar según cantidad de empresas

    # Caso 1: Usuario sin empresas → Mostrar error
    if len(empresas) == 0:
        return render(request, 'core/sin_empresas.html', {
            'title': 'Sin Acceso a Empresas',
        })

    # Caso 2: Usuario normal con 1 sola empresa → Auto-checkout
    if len(empresas) == 1 and not request.user.is_superuser:
        request.session['empresa_id'] = empresas[0].id
        messages.success(
            request,
            f'✓ Checkout automático: {empresas[0].nombre_comercial}'
        )
        return redirect('admin:index')

    # Caso 3: SUPERADMIN o usuario con múltiples empresas → Mostrar selector
    mostrar_buscador = len(empresas) > 10

    context = {
        'title': 'Checkout - Seleccionar Empresa',
        'empresas': empresas,
        'es_superuser': request.user.is_superuser,
        'mostrar_buscador': mostrar_buscador,
        'total_empresas': len(empresas),
    }
    return render(request, 'core/seleccionar_empresa.html', context)


@login_required
def cambiar_empresa(request):
    """
    Vista para CAMBIAR de empresa (re-checkout).

    Redirige al selector de empresa para hacer un nuevo checkout.
    Útil para:
    - Botón "Cambiar empresa" en el header
    - Superadmin que quiere cambiar de empresa específica a "Todas"
    - Usuario con múltiples empresas que quiere cambiar

    Returns:
        Redirect a selector de empresa con página de retorno
    """
    # Obtener página actual del referer o parámetro next
    next_url = request.GET.get('next') or request.META.get('HTTP_REFERER', '')

    # Limpiar checkout actual
    if 'empresa_id' in request.session:
        del request.session['empresa_id']

    messages.info(request, 'Selecciona una empresa para hacer checkout')

    # Pasar next_url al selector para que redirija de vuelta
    if next_url and '/admin/' in next_url:
        return redirect(f'/seleccionar-empresa/?next={next_url}')

    return redirect('core:seleccionar_empresa')
