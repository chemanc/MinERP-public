"""
Mixins para filtrado automático por empresa en ModelAdmin

EmpresaFilterMixin: Filtra queryset por empresa_actual automáticamente
"""
from django.contrib import admin


class EmpresaFilterMixin:
    """
    Mixin para filtrar automáticamente por empresa_actual en ModelAdmin.

    REGLAS CRÍTICAS DE ACCESO:
    1. Superuser (is_superuser=True):
       - Ve TODAS las empresas sin filtro
       - Puede crear/editar objetos de cualquier empresa
       - Ve filtro de empresa en list_filter

    2. Usuario normal (is_superuser=False):
       - Solo ve datos de su empresa_actual
       - Solo puede crear objetos en su empresa_actual
       - NO ve filtro de empresa en list_filter

    Uso:
        class MiModelAdmin(EmpresaFilterMixin, ModelAdmin):
            pass
    """

    def get_queryset(self, request):
        """
        Filtra queryset por empresa_actual.

        SUPERUSER en modo "Todas" (empresa_actual=None): Sin filtro (ve todo)
        SUPERUSER con empresa específica: Filtra por esa empresa
        Usuario normal: Solo su empresa_actual
        """
        qs = super().get_queryset(request)

        # Obtener empresa actual del request
        empresa_actual = getattr(request, 'empresa_actual', None)

        # CASO 1: Superadmin en modo "TODAS" (empresa_actual es None)
        if request.user.is_superuser and empresa_actual is None:
            return qs  # Sin filtro, ve todas las empresas

        # CASO 2: Empresa específica seleccionada (superadmin o usuario normal)
        if empresa_actual and hasattr(qs.model, 'empresa'):
            return qs.filter(empresa=empresa_actual)

        # CASO 3: Sin empresa asignada
        return qs.none()

    def save_form(self, request, form, change):
        """
        Retornar instancia del formulario sin modificar.

        La asignación de empresa se hace en save_model() para evitar
        problemas con ForeignKey no inicializados.
        """
        return super().save_form(request, form, change)

    def save_model(self, request, obj, form, change):
        """
        Asignar empresa automáticamente antes de guardar.

        Si el objeto no tiene empresa asignada (modo "Todas"),
        mostrar error y NO guardar.
        """
        # Asignar empresa ANTES de guardar (solo para nuevos objetos)
        if not change:
            # Verificar si el modelo tiene campo empresa
            if hasattr(obj.__class__, 'empresa'):
                empresa_actual = getattr(request, 'empresa_actual', None)

                if empresa_actual:
                    # Asignar empresa automáticamente
                    obj.empresa = empresa_actual
                else:
                    # Sin empresa_actual (modo "Todas" del superuser)
                    from django.contrib import messages
                    from django.core.exceptions import ValidationError
                    messages.error(
                        request,
                        'Debe seleccionar una empresa específica en el selector de empresas (navbar) '
                        'para crear nuevos registros. No puede crear registros en modo "Todas las empresas".'
                    )
                    raise ValidationError(
                        'Debe seleccionar una empresa específica para crear registros.'
                    )

        super().save_model(request, obj, form, change)

    def save_formset(self, request, form, formset, change):
        """
        Asignar empresa automáticamente a objetos de formsets inline.

        CRÍTICO: Este método maneja TODOS los inline formsets (CuentaBancaria,
        EventoLaboral, HistorialSueldo, etc.) asignando empresa_id automáticamente.
        """
        instances = formset.save(commit=False)
        empresa_actual = getattr(request, 'empresa_actual', None)

        for instance in instances:
            # Solo asignar empresa a objetos nuevos que tengan el campo empresa
            if not instance.pk and hasattr(instance.__class__, 'empresa'):
                if empresa_actual:
                    instance.empresa = empresa_actual
                else:
                    # Sin empresa_actual (modo "Todas" del superuser)
                    from django.contrib import messages
                    from django.core.exceptions import ValidationError
                    messages.error(
                        request,
                        f'No se puede crear {instance._meta.verbose_name} sin seleccionar una empresa específica.'
                    )
                    raise ValidationError(
                        'Debe seleccionar una empresa específica para crear registros inline.'
                    )

            instance.save()

        # Guardar relaciones ManyToMany
        formset.save_m2m()

        # Permitir que subclases extiendan este método
        # NO llamar a super() porque formset.save() ya fue llamado
        # Las subclases pueden sobrescribir completamente este método si necesitan lógica especial

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """
        Filtrar opciones de FK por empresa_actual.

        SUPERUSER: Ve todas las opciones
        Usuario normal: Solo opciones de su empresa_actual
        """
        # Superuser ve todo
        if request.user.is_superuser:
            return super().formfield_for_foreignkey(db_field, request, **kwargs)

        # Usuario normal: Filtrar por empresa_actual
        if hasattr(db_field.related_model, 'empresa'):
            if hasattr(request, 'empresa_actual') and request.empresa_actual:
                kwargs["queryset"] = db_field.related_model.objects.filter(
                    empresa=request.empresa_actual
                )

        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def get_list_display(self, request):
        """
        Ocultar columna 'empresa' cuando hay empresa específica seleccionada.

        SUPERUSER en modo "Todas": Muestra columna empresa
        SUPERUSER con empresa específica: Oculta columna empresa
        Usuario normal: Oculta columna empresa (solo tiene una)
        """
        list_display = super().get_list_display(request)

        # Obtener empresa actual
        empresa_actual = getattr(request, 'empresa_actual', None)

        # CASO 1: Superadmin en modo "TODAS" - MOSTRAR columna empresa
        if request.user.is_superuser and empresa_actual is None:
            return list_display

        # CASO 2: Empresa específica seleccionada - OCULTAR columna empresa
        if list_display and 'empresa' in list_display:
            list_display = tuple(f for f in list_display if f != 'empresa')

        return list_display

    def get_list_filter(self, request):
        """
        Ocultar filtro de empresa cuando hay empresa específica seleccionada.

        SUPERUSER en modo "Todas": Muestra filtro empresa
        SUPERUSER con empresa específica: Oculta filtro empresa
        Usuario normal: Oculta filtro empresa (solo tiene una)
        """
        list_filter = super().get_list_filter(request)

        # Obtener empresa actual
        empresa_actual = getattr(request, 'empresa_actual', None)

        # CASO 1: Superadmin en modo "TODAS" - MOSTRAR filtro empresa
        if request.user.is_superuser and empresa_actual is None:
            return list_filter

        # CASO 2: Empresa específica seleccionada - OCULTAR filtro empresa
        if list_filter:
            list_filter = [
                f for f in list_filter
                if not (isinstance(f, tuple) and f[0] == 'empresa')
                   and not (isinstance(f, str) and f == 'empresa')
            ]

        return list_filter

    def has_change_permission(self, request, obj=None):
        """
        Validar que el usuario tenga permiso para editar el objeto.

        SUPERUSER: Siempre True (puede editar cualquier empresa)
        Usuario normal: Solo si obj.empresa == request.empresa_actual
        """
        # Permiso base de Django
        has_perm = super().has_change_permission(request, obj)
        if not has_perm:
            return False

        # Superuser: Acceso total
        if request.user.is_superuser:
            return True

        # Usuario normal: Validar empresa
        if obj and hasattr(obj, 'empresa'):
            if obj.empresa != request.empresa_actual:
                return False

        return True

    def has_delete_permission(self, request, obj=None):
        """
        Validar que el usuario tenga permiso para eliminar el objeto.

        SUPERUSER: Siempre True (puede eliminar cualquier empresa)
        Usuario normal: Solo si obj.empresa == request.empresa_actual
        """
        # Permiso base de Django
        has_perm = super().has_delete_permission(request, obj)
        if not has_perm:
            return False

        # Superuser: Acceso total
        if request.user.is_superuser:
            return True

        # Usuario normal: Validar empresa
        if obj and hasattr(obj, 'empresa'):
            if obj.empresa != request.empresa_actual:
                return False

        return True

    def get_readonly_fields(self, request, obj=None):
        """
        Hacer campo 'empresa' readonly si es edición (no cambiar empresa de objeto existente).

        SUPERUSER: Puede cambiar empresa incluso en edición
        Usuario normal: empresa es readonly en edición
        """
        readonly = super().get_readonly_fields(request, obj)

        # Si es edición y modelo tiene empresa
        if obj and hasattr(obj, 'empresa'):
            # Usuario normal no puede cambiar empresa
            if not request.user.is_superuser:
                if 'empresa' not in readonly:
                    readonly = list(readonly) + ['empresa']

        return readonly

    def get_exclude(self, request, obj=None):
        """
        Excluir campo 'empresa' del formulario.

        La empresa se asigna automáticamente desde request.empresa_actual.
        El usuario NO debe verla ni elegirla manualmente en el formulario.
        """
        exclude = super().get_exclude(request, obj) or []

        # Si el modelo tiene campo empresa y estamos creando un nuevo objeto
        if hasattr(self.model, 'empresa') and obj is None:
            # Excluir empresa del formulario (se asignará automáticamente en save_model)
            if 'empresa' not in exclude:
                exclude = list(exclude) + ['empresa']

        return exclude
