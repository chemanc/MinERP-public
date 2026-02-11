"""
Widgets personalizados para la gestión de permisos
Estilo filter_horizontal de Django pero personalizado para permisos CRUD
"""

from django import forms
from django.utils.safestring import mark_safe
from apps.autenticacion.choices import MODELOS_POR_MODULO, ModuloSistema


class PermisosFilterHorizontalWidget(forms.Widget):
    """
    Widget personalizado tipo filter_horizontal que muestra:
    - Por cada módulo: columna izquierda (disponibles) | flechas | columna derecha (seleccionados)
    - Para cada modelo seleccionado: checkboxes CRUD (Ver, Crear, Editar, Eliminar)
    """

    def __init__(self, attrs=None):
        super().__init__(attrs)
        self.modulos = MODELOS_POR_MODULO

    def render(self, name, value, attrs=None, renderer=None):
        """
        Renderiza el widget con filter_horizontal por módulo
        value estructura: {modulo: {modelo: {puede_ver, puede_crear, puede_editar, puede_eliminar}}}
        """
        if value is None:
            value = {}

        widget_id = attrs.get('id', 'id_permisos') if attrs else 'id_permisos'
        html_parts = [f'<div class="permisos-filter-widget" id="{widget_id}">']

        # Iterar por cada módulo
        for modulo_key, modulo_label in ModuloSistema.choices:
            modelos_disponibles = self.modulos.get(modulo_key, [])

            if not modelos_disponibles:
                continue

            # Obtener modelos seleccionados para este módulo
            modelos_seleccionados_dict = value.get(modulo_key, {})
            modelos_seleccionados = list(modelos_seleccionados_dict.keys())
            modelos_no_seleccionados = [m for m in modelos_disponibles if m not in modelos_seleccionados]

            html_parts.append(f'''
            <fieldset class="modulo-section">
                <legend><strong>{modulo_label}</strong></legend>
                <div class="filter-container" data-modulo="{modulo_key}">
                    <!-- Columna izquierda: Modelos disponibles -->
                    <div class="filter-column">
                        <label>Disponibles:</label>
                        <select multiple class="modelos-disponibles" data-modulo="{modulo_key}" size="10">
            ''')

            for modelo in modelos_no_seleccionados:
                html_parts.append(f'<option value="{modelo}">{modelo}</option>')

            html_parts.append('''
                        </select>
                    </div>

                    <!-- Columna del medio: Flechas -->
                    <div class="filter-arrows">
                        <button type="button" class="btn-add-all" data-modulo="''' + modulo_key + '''" title="Agregar todos">
                            <span>&raquo;</span>
                        </button>
                        <button type="button" class="btn-add" data-modulo="''' + modulo_key + '''" title="Agregar seleccionados">
                            <span>&rsaquo;</span>
                        </button>
                        <button type="button" class="btn-remove" data-modulo="''' + modulo_key + '''" title="Quitar seleccionados">
                            <span>&lsaquo;</span>
                        </button>
                        <button type="button" class="btn-remove-all" data-modulo="''' + modulo_key + '''" title="Quitar todos">
                            <span>&laquo;</span>
                        </button>
                    </div>

                    <!-- Columna derecha: Modelos seleccionados -->
                    <div class="filter-column">
                        <label>Seleccionados:</label>
                        <select multiple class="modelos-seleccionados" data-modulo="''' + modulo_key + '''" size="10">
            ''')

            for modelo in modelos_seleccionados:
                html_parts.append(f'<option value="{modelo}">{modelo}</option>')

            html_parts.append('''
                        </select>
                    </div>
                </div>

                <!-- Tabla de permisos CRUD para modelos seleccionados -->
                <div class="permisos-crud-table" data-modulo="''' + modulo_key + '''">
                    <h4>Permisos CRUD:</h4>
                    <table>
                        <thead>
                            <tr>
                                <th>Modelo</th>
                                <th><input type="checkbox" class="select-all-ver" data-modulo="''' + modulo_key + '''"> Ver</th>
                                <th><input type="checkbox" class="select-all-crear" data-modulo="''' + modulo_key + '''"> Crear</th>
                                <th><input type="checkbox" class="select-all-editar" data-modulo="''' + modulo_key + '''"> Editar</th>
                                <th><input type="checkbox" class="select-all-eliminar" data-modulo="''' + modulo_key + '''"> Eliminar</th>
                            </tr>
                        </thead>
                        <tbody class="crud-tbody" data-modulo="''' + modulo_key + '''">
            ''')

            # Renderizar filas de permisos para modelos seleccionados
            for modelo in modelos_seleccionados:
                permisos = modelos_seleccionados_dict.get(modelo, {})
                puede_ver = 'checked' if permisos.get('puede_ver', False) else ''
                puede_crear = 'checked' if permisos.get('puede_crear', False) else ''
                puede_editar = 'checked' if permisos.get('puede_editar', False) else ''
                puede_eliminar = 'checked' if permisos.get('puede_eliminar', False) else ''

                html_parts.append(f'''
                    <tr data-modelo="{modelo}">
                        <td><strong>{modelo}</strong></td>
                        <td><input type="checkbox" name="{name}_{modulo_key}_{modelo}_ver" {puede_ver} data-permiso="ver"></td>
                        <td><input type="checkbox" name="{name}_{modulo_key}_{modelo}_crear" {puede_crear} data-permiso="crear"></td>
                        <td><input type="checkbox" name="{name}_{modulo_key}_{modelo}_editar" {puede_editar} data-permiso="editar"></td>
                        <td><input type="checkbox" name="{name}_{modulo_key}_{modelo}_eliminar" {puede_eliminar} data-permiso="eliminar"></td>
                    </tr>
                ''')

            html_parts.append('''
                        </tbody>
                    </table>
                </div>
            </fieldset>
            ''')

        html_parts.append('</div>')

        # Agregar JavaScript y CSS
        html_parts.append(self._get_javascript())
        html_parts.append(self._get_styles())

        return mark_safe(''.join(html_parts))

    def _get_javascript(self):
        """JavaScript para manejar las interacciones del widget"""
        return '''
        <script>
        (function() {
            'use strict';

            document.addEventListener('DOMContentLoaded', function() {
                initPermisoFilterWidget();
            });

            function initPermisoFilterWidget() {
                // Botones de agregar/quitar
                document.querySelectorAll('.btn-add').forEach(btn => {
                    btn.addEventListener('click', function(e) {
                        e.preventDefault();
                        const modulo = this.dataset.modulo;
                        moverModelos(modulo, 'disponibles', 'seleccionados');
                    });
                });

                document.querySelectorAll('.btn-add-all').forEach(btn => {
                    btn.addEventListener('click', function(e) {
                        e.preventDefault();
                        const modulo = this.dataset.modulo;
                        moverTodos(modulo, 'disponibles', 'seleccionados');
                    });
                });

                document.querySelectorAll('.btn-remove').forEach(btn => {
                    btn.addEventListener('click', function(e) {
                        e.preventDefault();
                        const modulo = this.dataset.modulo;
                        moverModelos(modulo, 'seleccionados', 'disponibles');
                    });
                });

                document.querySelectorAll('.btn-remove-all').forEach(btn => {
                    btn.addEventListener('click', function(e) {
                        e.preventDefault();
                        const modulo = this.dataset.modulo;
                        moverTodos(modulo, 'seleccionados', 'disponibles');
                    });
                });

                // Checkboxes "Seleccionar todos"
                document.querySelectorAll('.select-all-ver, .select-all-crear, .select-all-editar, .select-all-eliminar').forEach(checkbox => {
                    checkbox.addEventListener('change', function() {
                        const modulo = this.dataset.modulo;
                        const permiso = this.className.replace('select-all-', '');
                        const isChecked = this.checked;

                        const tbody = document.querySelector(`.crud-tbody[data-modulo="${modulo}"]`);
                        tbody.querySelectorAll(`input[data-permiso="${permiso}"]`).forEach(input => {
                            input.checked = isChecked;
                        });
                    });
                });

                // Auto-marcar "Ver" cuando se marca cualquier otro permiso
                document.querySelectorAll('.crud-tbody input[type="checkbox"]').forEach(checkbox => {
                    checkbox.addEventListener('change', function() {
                        const permiso = this.dataset.permiso;
                        if (permiso !== 'ver' && this.checked) {
                            const row = this.closest('tr');
                            const verCheckbox = row.querySelector('input[data-permiso="ver"]');
                            if (verCheckbox) {
                                verCheckbox.checked = true;
                            }
                        }
                    });
                });
            }

            function moverModelos(modulo, origen, destino) {
                const selectOrigen = document.querySelector(`.modelos-${origen}[data-modulo="${modulo}"]`);
                const selectDestino = document.querySelector(`.modelos-${destino}[data-modulo="${modulo}"]`);
                const tbody = document.querySelector(`.crud-tbody[data-modulo="${modulo}"]`);

                const seleccionados = Array.from(selectOrigen.selectedOptions);

                seleccionados.forEach(option => {
                    const modelo = option.value;

                    // Mover option
                    selectDestino.appendChild(option);

                    if (destino === 'seleccionados') {
                        // Agregar fila a tabla CRUD
                        agregarFilaCRUD(tbody, modulo, modelo);
                    } else {
                        // Eliminar fila de tabla CRUD
                        eliminarFilaCRUD(tbody, modelo);
                    }
                });

                // Ordenar alfabéticamente
                ordenarSelect(selectDestino);
            }

            function moverTodos(modulo, origen, destino) {
                const selectOrigen = document.querySelector(`.modelos-${origen}[data-modulo="${modulo}"]`);
                const selectDestino = document.querySelector(`.modelos-${destino}[data-modulo="${modulo}"]`);
                const tbody = document.querySelector(`.crud-tbody[data-modulo="${modulo}"]`);

                Array.from(selectOrigen.options).forEach(option => {
                    const modelo = option.value;

                    // Mover option
                    selectDestino.appendChild(option);

                    if (destino === 'seleccionados') {
                        // Agregar fila a tabla CRUD
                        agregarFilaCRUD(tbody, modulo, modelo);
                    } else {
                        // Eliminar fila de tabla CRUD
                        eliminarFilaCRUD(tbody, modelo);
                    }
                });

                // Ordenar alfabéticamente
                ordenarSelect(selectDestino);
            }

            function agregarFilaCRUD(tbody, modulo, modelo) {
                // Evitar duplicados
                if (tbody.querySelector(`tr[data-modelo="${modelo}"]`)) {
                    return;
                }

                const nombreCampo = tbody.closest('.permisos-filter-widget').id.replace('id_', '');
                const tr = document.createElement('tr');
                tr.dataset.modelo = modelo;
                tr.innerHTML = `
                    <td><strong>${modelo}</strong></td>
                    <td><input type="checkbox" name="${nombreCampo}_${modulo}_${modelo}_ver" checked data-permiso="ver"></td>
                    <td><input type="checkbox" name="${nombreCampo}_${modulo}_${modelo}_crear" data-permiso="crear"></td>
                    <td><input type="checkbox" name="${nombreCampo}_${modulo}_${modelo}_editar" data-permiso="editar"></td>
                    <td><input type="checkbox" name="${nombreCampo}_${modulo}_${modelo}_eliminar" data-permiso="eliminar"></td>
                `;

                // Agregar event listener para auto-marcar "Ver"
                tr.querySelectorAll('input[data-permiso]').forEach(checkbox => {
                    checkbox.addEventListener('change', function() {
                        const permiso = this.dataset.permiso;
                        if (permiso !== 'ver' && this.checked) {
                            const verCheckbox = tr.querySelector('input[data-permiso="ver"]');
                            if (verCheckbox) {
                                verCheckbox.checked = true;
                            }
                        }
                    });
                });

                tbody.appendChild(tr);
            }

            function eliminarFilaCRUD(tbody, modelo) {
                const tr = tbody.querySelector(`tr[data-modelo="${modelo}"]`);
                if (tr) {
                    tr.remove();
                }
            }

            function ordenarSelect(select) {
                const options = Array.from(select.options);
                options.sort((a, b) => a.text.localeCompare(b.text));
                options.forEach(option => select.appendChild(option));
            }
        })();
        </script>
        '''

    def _get_styles(self):
        """CSS para el widget - Adaptado a tema Unfold (purple)"""
        return '''
        <style>
        .permisos-filter-widget {
            margin: 20px 0;
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 20px;
        }

        .modulo-section {
            border: 2px solid #e9d5ff;
            padding: 16px;
            border-radius: 8px;
            background: linear-gradient(135deg, #faf5ff 0%, #f3e8ff 100%);
            box-shadow: 0 2px 8px rgba(168, 85, 247, 0.1);
            transition: all 0.3s ease;
        }

        .modulo-section:hover {
            border-color: #c084fc;
            box-shadow: 0 4px 16px rgba(168, 85, 247, 0.2);
        }

        .modulo-section legend {
            padding: 8px 16px;
            color: #fff;
            background: linear-gradient(135deg, #a855f7 0%, #9333ea 100%);
            border-radius: 6px;
            font-size: 14px;
            font-weight: 600;
            box-shadow: 0 2px 6px rgba(168, 85, 247, 0.3);
            border: none;
        }

        .filter-container {
            display: flex;
            gap: 12px;
            align-items: flex-start;
            margin-bottom: 16px;
        }

        .filter-column {
            flex: 1;
        }

        .filter-column label {
            display: block;
            font-weight: 600;
            margin-bottom: 6px;
            color: #581c87;
            font-size: 13px;
        }

        .filter-column select {
            width: 100%;
            padding: 8px;
            border: 2px solid #e9d5ff;
            border-radius: 6px;
            font-size: 12px;
            background-color: #fff;
            transition: border-color 0.2s;
        }

        .filter-column select:focus {
            outline: none;
            border-color: #a855f7;
            box-shadow: 0 0 0 3px rgba(168, 85, 247, 0.1);
        }

        .filter-arrows {
            display: flex;
            flex-direction: column;
            justify-content: center;
            gap: 8px;
            padding-top: 28px;
        }

        .filter-arrows button {
            background: linear-gradient(135deg, #a855f7 0%, #9333ea 100%);
            color: white;
            border: none;
            padding: 6px 10px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 14px;
            transition: all 0.2s;
            box-shadow: 0 2px 4px rgba(168, 85, 247, 0.2);
        }

        .filter-arrows button:hover {
            background: linear-gradient(135deg, #9333ea 0%, #7e22ce 100%);
            box-shadow: 0 4px 8px rgba(168, 85, 247, 0.3);
            transform: translateY(-1px);
        }

        .filter-arrows button:active {
            transform: translateY(0);
        }

        .filter-arrows button span {
            display: block;
        }

        .permisos-crud-table {
            margin-top: 16px;
        }

        .permisos-crud-table h4 {
            margin-bottom: 8px;
            color: #7e22ce;
            font-size: 13px;
            font-weight: 600;
        }

        .permisos-crud-table table {
            width: 100%;
            border-collapse: collapse;
            background-color: white;
            border: 2px solid #e9d5ff;
            border-radius: 6px;
            overflow: hidden;
            font-size: 12px;
        }

        .permisos-crud-table th,
        .permisos-crud-table td {
            padding: 8px;
            text-align: left;
            border-bottom: 1px solid #f3e8ff;
        }

        .permisos-crud-table th {
            background: linear-gradient(135deg, #a855f7 0%, #9333ea 100%);
            font-weight: 600;
            color: #fff;
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .permisos-crud-table th input[type="checkbox"] {
            margin-right: 4px;
            cursor: pointer;
        }

        .permisos-crud-table tbody tr {
            background-color: #fff;
            transition: background-color 0.2s;
        }

        .permisos-crud-table tbody tr:hover {
            background-color: #faf5ff;
        }

        .permisos-crud-table tbody tr:last-child td {
            border-bottom: none;
        }

        .permisos-crud-table td {
            color: #333;
        }

        .permisos-crud-table td:first-child {
            font-weight: 600;
            color: #581c87;
        }

        .permisos-crud-table td input[type="checkbox"] {
            cursor: pointer;
            width: 16px;
            height: 16px;
            accent-color: #a855f7;
        }

        .crud-tbody:empty::before {
            content: "No hay modelos seleccionados";
            display: block;
            padding: 20px;
            text-align: center;
            color: #9ca3af;
            font-style: italic;
            font-size: 12px;
        }

        /* Responsive: Mobile (1 columna) */
        @media (max-width: 768px) {
            .permisos-filter-widget {
                grid-template-columns: 1fr;
                gap: 16px;
            }

            .filter-container {
                flex-direction: column;
                gap: 12px;
            }

            .filter-arrows {
                flex-direction: row;
                padding-top: 0;
                justify-content: center;
            }

            .filter-column select {
                min-height: 120px;
            }

            .permisos-crud-table table {
                font-size: 11px;
            }

            .permisos-crud-table th,
            .permisos-crud-table td {
                padding: 6px;
            }

            .modulo-section legend {
                font-size: 13px;
                padding: 6px 12px;
            }
        }

        /* Tablet (1 columna también) */
        @media (min-width: 769px) and (max-width: 1024px) {
            .permisos-filter-widget {
                grid-template-columns: 1fr;
                gap: 18px;
            }
        }
        </style>
        '''

    def value_from_datadict(self, data, files, name):
        """
        Extrae los valores del formulario POST y devuelve un dict estructurado
        Estructura: {modulo: {modelo: {puede_ver, puede_crear, puede_editar, puede_eliminar}}}
        """
        result = {}

        for modulo_key, modulo_label in ModuloSistema.choices:
            modelos = self.modulos.get(modulo_key, [])

            for modelo in modelos:
                puede_ver = f"{name}_{modulo_key}_{modelo}_ver" in data
                puede_crear = f"{name}_{modulo_key}_{modelo}_crear" in data
                puede_editar = f"{name}_{modulo_key}_{modelo}_editar" in data
                puede_eliminar = f"{name}_{modulo_key}_{modelo}_eliminar" in data

                # Solo guardar si tiene al menos un permiso
                if puede_ver or puede_crear or puede_editar or puede_eliminar:
                    if modulo_key not in result:
                        result[modulo_key] = {}

                    result[modulo_key][modelo] = {
                        'puede_ver': puede_ver,
                        'puede_crear': puede_crear,
                        'puede_editar': puede_editar,
                        'puede_eliminar': puede_eliminar,
                    }

        return result
