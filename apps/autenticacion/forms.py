"""
Forms personalizados para gestión de usuarios y permisos
"""

from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import transaction
from apps.autenticacion.models import PerfilUsuario, PermisoModulo
from apps.autenticacion.widgets import PermisosFilterHorizontalWidget


class PerfilUsuarioChangeForm(forms.ModelForm):
    """
    Form para editar PerfilUsuario (sin tocar User)
    Usado solo en edición (change), no en creación (add)
    """
    # Campos del User (readonly, solo para mostrar)
    username = forms.CharField(
        required=False,
        disabled=True,
        label='Nombre de usuario'
    )

    email = forms.EmailField(
        required=False,
        disabled=True,
        label='Correo electrónico'
    )

    nombre_completo = forms.CharField(
        required=False,
        disabled=True,
        label='Nombre completo'
    )

    is_active = forms.BooleanField(
        required=False,
        label='Usuario activo',
        help_text='Si está desmarcado, el usuario no podrá iniciar sesión.'
    )

    # Campo personalizado para permisos con widget filter_horizontal por módulo
    permisos = forms.Field(
        required=False,
        widget=PermisosFilterHorizontalWidget(),
        label='Permisos por Módulo',
        help_text='Seleccione los modelos que el usuario puede acceder en cada módulo. Use las flechas para mover modelos entre disponibles y seleccionados.'
    )

    class Meta:
        model = PerfilUsuario
        fields = ['socio', 'solo_lectura']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance and self.instance.pk:
            # Prellenar campos del User
            user = self.instance.user
            self.fields['username'].initial = user.username
            self.fields['email'].initial = user.email
            self.fields['nombre_completo'].initial = user.get_full_name() or '-'
            self.fields['is_active'].initial = user.is_active

            # Prellenar permisos existentes
            # Estructura: {modulo: {modelo: {puede_ver, puede_crear, puede_editar, puede_eliminar}}}
            permisos_dict = {}
            for permiso in self.instance.permisos.all():
                if permiso.modulo not in permisos_dict:
                    permisos_dict[permiso.modulo] = {}

                permisos_dict[permiso.modulo][permiso.modelo] = {
                    'puede_ver': permiso.puede_ver,
                    'puede_crear': permiso.puede_crear,
                    'puede_editar': permiso.puede_editar,
                    'puede_eliminar': permiso.puede_eliminar,
                }

            self.fields['permisos'].initial = permisos_dict

    def save(self, commit=True):
        """Guardar cambios y actualizar is_active del User"""
        perfil = super().save(commit=False)

        # Actualizar is_active del User
        if 'is_active' in self.changed_data:
            perfil.user.is_active = self.cleaned_data['is_active']
            perfil.user.save()

        if commit:
            perfil.save()
            self.save_m2m()

        # Nota: Los permisos se procesan en PerfilUsuarioAdmin.save_model()
        # directamente desde request.POST para mejor control

        return perfil
