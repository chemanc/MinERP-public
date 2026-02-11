"""
Widgets personalizados para el módulo Core
"""
from django import forms
from django.forms.widgets import DateInput
from django.utils.html import format_html
from django.utils.safestring import mark_safe


class ColorRadioSelect(forms.RadioSelect):
    """
    Widget personalizado para mostrar colores como opciones visuales con radio buttons.
    Muestra cada color con un círculo coloreado junto al nombre.
    """
    template_name = 'django/forms/widgets/radio.html'

    def render(self, name, value, attrs=None, renderer=None):
        """Renderizar widget con HTML personalizado"""
        # Obtener las opciones del widget
        html_parts = []

        # Estilos CSS inline para el widget
        html_parts.append('''
        <style>
            .color-radio-select {
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
                gap: 12px;
                margin-top: 8px;
            }
            .color-radio-option {
                position: relative;
            }
            .color-radio-option input[type="radio"] {
                position: absolute;
                opacity: 0;
                cursor: pointer;
                width: 100%;
                height: 100%;
                z-index: 10;
            }
            .color-radio-label {
                display: flex;
                align-items: center;
                gap: 12px;
                padding: 12px 16px;
                border: 2px solid #e5e7eb;
                border-radius: 8px;
                cursor: pointer;
                transition: all 0.2s ease;
                background: white;
            }
            [data-theme="dark"] .color-radio-label,
            .dark .color-radio-label {
                background: #1f2937;
                border-color: #374151;
            }
            .color-radio-option input[type="radio"]:checked ~ .color-radio-label {
                border-color: #a855f7;
                background: rgba(168, 85, 247, 0.05);
            }
            [data-theme="dark"] .color-radio-option input[type="radio"]:checked ~ .color-radio-label,
            .dark .color-radio-option input[type="radio"]:checked ~ .color-radio-label {
                background: rgba(168, 85, 247, 0.15);
            }
            .color-radio-label:hover {
                border-color: #a855f7;
                transform: translateY(-2px);
                box-shadow: 0 4px 12px rgba(168, 85, 247, 0.15);
            }
            .color-preview {
                width: 32px;
                height: 32px;
                border-radius: 6px;
                border: 2px solid rgba(0, 0, 0, 0.1);
                flex-shrink: 0;
            }
            .color-name {
                font-size: 14px;
                font-weight: 500;
                color: #374151;
            }
            [data-theme="dark"] .color-name,
            .dark .color-name {
                color: #d1d5db;
            }
        </style>
        ''')

        # Contenedor principal
        html_parts.append('<div class="color-radio-select">')

        # Iterar sobre las choices y crear opciones
        for option_value, option_label in self.choices:
            checked = 'checked' if str(value) == str(option_value) else ''
            html_parts.append(f'''
            <div class="color-radio-option">
                <input
                    type="radio"
                    name="{name}"
                    value="{option_value}"
                    id="id_{name}_{option_value.replace('#', '')}"
                    {checked}
                />
                <label class="color-radio-label" for="id_{name}_{option_value.replace('#', '')}">
                    <div class="color-preview" style="background-color: {option_value};"></div>
                    <span class="color-name">{option_label}</span>
                </label>
            </div>
            ''')

        html_parts.append('</div>')

        return mark_safe(''.join(html_parts))


class DatePickerWidget(DateInput):
    """
    Widget de fecha personalizado con selector de año mejorado.

    Usa el input type="date" nativo del navegador que incluye:
    - Selector de año integrado
    - Mejor UX en móviles
    - Compatibilidad con todos los navegadores modernos
    - Formato consistente (YYYY-MM-DD)
    """
    input_type = 'date'

    def __init__(self, attrs=None, format=None):
        default_attrs = {
            'class': 'vDateField',
            'style': 'width: 100%; max-width: 200px;',
            'placeholder': 'DD/MM/AAAA'
        }
        if attrs:
            default_attrs.update(attrs)

        # Formato ISO 8601 (YYYY-MM-DD) requerido por input type="date"
        super().__init__(attrs=default_attrs, format='%Y-%m-%d')
