"""
Mixins globales para Django Admin
Provee configuraciones compartidas para hacer formularios más compactos y minimalistas
"""

from django.db import models
from django.forms import Textarea, TextInput


class CompactFormMixin:
    """
    Mixin para hacer formularios más compactos y minimalistas

    Características:
    - Reduce altura de TextAreas (descripción, observaciones, etc.)
    - Configura resize vertical para mejor UX
    - Aplica estilos consistentes en todo el sistema

    Uso:
        class MiModelAdmin(CompactFormMixin, ModelAdmin):
            pass

    IMPORTANTE: CompactFormMixin debe ir ANTES de ModelAdmin en la herencia
    """

    formfield_overrides = {
        models.TextField: {
            'widget': Textarea(attrs={
                'rows': 2,
                'style': 'resize: vertical; min-height: 50px;'
            })
        },
    }

    @staticmethod
    def get_textarea_widget(rows=2):
        """
        Helper para obtener un Textarea con filas personalizadas

        Args:
            rows (int): Número de filas (default: 2)

        Uso:
            formfield_overrides = {
                models.TextField: {'widget': CompactFormMixin.get_textarea_widget(4)}
            }
        """
        return Textarea(attrs={
            'rows': rows,
            'style': 'resize: vertical; min-height: 50px;'
        })
