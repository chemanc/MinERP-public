"""
Admin para Cuentas Financieras y Detalles de Venta
"""
from unfold.admin import ModelAdmin
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from apps.finanzas.models import CuentaFinanciera, DetalleVenta
from apps.core.admin_mixins import CompactFormMixin
from apps.core.mixins import EmpresaFilterMixin


class CuentaFinancieraAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para Cuentas Financieras con dashboard de saldos"""
    list_display = [
        'nombre', 'tipo_cuenta', 'saldo_actual_display', 'estado_saldo_display', 'activa'
    ]
    list_filter = ['tipo_cuenta', 'activa']
    search_fields = ['nombre', 'descripcion']
    readonly_fields = [
        'saldo_actual_display', 'estado_saldo_display', 'resumen_movimientos',
        'created_by', 'created_at', 'updated_at'
    ]

    fieldsets = (
        ('Información de la Cuenta', {
            'fields': ('nombre', 'descripcion', 'tipo_cuenta', 'activa')
        }),
        ('Estado Financiero', {
            'fields': ('saldo_actual_display', 'estado_saldo_display')
        }),
        ('Movimientos Recientes', {
            'fields': ('resumen_movimientos',),
            'classes': ('collapse',)
        }),
        ('Auditoría', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def saldo_actual_display(self, obj):
        """Saldo actual con colores"""
        saldo = float(obj.saldo_actual)
        if saldo > 0:
            return format_html(
                '<span style="color: green; font-weight: bold;">S/ {}</span>',
                '{:.2f}'.format(saldo)
            )
        elif saldo < 0:
            return format_html(
                '<span style="color: red; font-weight: bold;">S/ {}</span>',
                '{:.2f}'.format(saldo)
            )
        else:
            return format_html('<span style="color: gray;">S/ 0.00</span>')
    saldo_actual_display.short_description = "Saldo Actual"

    def estado_saldo_display(self, obj):
        """Estado del saldo con iconos"""
        if obj.tiene_saldo_suficiente:
            return format_html('<span style="color: green; font-size: 16px;">✅ POSITIVO</span>')
        else:
            return format_html('<span style="color: red; font-size: 16px;">❌ NEGATIVO/CERO</span>')
    estado_saldo_display.short_description = "Estado"

    def resumen_movimientos(self, obj):
        """Resumen de movimientos recientes"""
        if not obj.pk:
            return "Guardar primero para ver movimientos"

        # Últimos ingresos
        ingresos_recientes = obj.ingresos.order_by('-fecha')[:5]
        # Últimos egresos
        egresos_recientes = obj.egresos.order_by('-fecha')[:5]

        html = f'''
        <div style="background: #f8f9fa; padding: 15px; border-radius: 5px;">
            <h4 style="margin-top: 0;">💹 Resumen de Movimientos</h4>

            <div style="display: flex; gap: 20px;">
                <div style="flex: 1;">
                    <h5 style="color: green;">📈 Últimos Ingresos</h5>
                    <ul style="margin: 0; padding-left: 20px;">
        '''

        if ingresos_recientes:
            for ingreso in ingresos_recientes:
                html += '<li>{}: S/{:.2f} - {}</li>'.format(
                    ingreso.fecha, float(ingreso.monto_bruto), ingreso.tipo_ingreso.nombre
                )
        else:
            html += '<li style="color: gray;">No hay ingresos registrados</li>'

        html += '''
                    </ul>
                </div>
                <div style="flex: 1;">
                    <h5 style="color: red;">📉 Últimos Egresos</h5>
                    <ul style="margin: 0; padding-left: 20px;">
        '''

        if egresos_recientes:
            for egreso in egresos_recientes:
                html += '<li>{}: S/{:.2f} - {}</li>'.format(
                    egreso.fecha, float(egreso.monto), egreso.tipo_egreso.nombre
                )
        else:
            html += '<li style="color: gray;">No hay egresos registrados</li>'

        html += '''
                    </ul>
                </div>
            </div>
        </div>
        '''

        return mark_safe(html)
    resumen_movimientos.short_description = "Movimientos Recientes"

    def save_model(self, request, obj, form, change):
        """Asignar created_by automáticamente"""
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class DetalleVentaAdmin(EmpresaFilterMixin, CompactFormMixin, ModelAdmin):
    """Admin para Detalles de Venta con análisis costo-beneficio"""
    list_display = [
        'fecha_venta', 'tipo_procesamiento', 'monto_venta_bruto',
        'beneficio_neto_display', 'margen_display', 'rentabilidad_display'
    ]
    list_filter = ['tipo_procesamiento', 'fecha_venta']
    search_fields = ['lugar_venta', 'observaciones']
    filter_horizontal = ['responsables_venta']
    readonly_fields = [
        'costos_total_display', 'beneficio_neto_display', 'margen_display',
        'rentabilidad_display', 'analisis_costos', 'created_by', 'created_at', 'updated_at'
    ]

    fieldsets = (
        ('Información de la Venta', {
            'fields': ('tipo_procesamiento', 'lugar_venta', 'fecha_venta', 'responsables_venta', 'monto_venta_bruto')
        }),
        ('Costos de la Venta', {
            'fields': ('costo_flete', 'costo_procesamiento', 'costo_insumos', 'costos_total_display')
        }),
        ('Análisis Financiero', {
            'fields': ('beneficio_neto_display', 'margen_display', 'rentabilidad_display')
        }),
        ('Análisis Detallado de Costos', {
            'fields': ('analisis_costos',),
            'classes': ('collapse',)
        }),
        ('Observaciones', {
            'fields': ('observaciones',)
        }),
        ('Auditoría', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def costos_total_display(self, obj):
        """Total de costos"""
        return format_html('S/ {:.2f}', obj.costos_intrínsecos_total)
    costos_total_display.short_description = "Total Costos"

    def beneficio_neto_display(self, obj):
        """Beneficio neto con colores"""
        beneficio = obj.beneficio_neto
        if beneficio > 0:
            return format_html(
                '<span style="color: green; font-weight: bold;">S/ {:.2f}</span>',
                beneficio
            )
        else:
            return format_html(
                '<span style="color: red; font-weight: bold;">S/ {:.2f}</span>',
                beneficio
            )
    beneficio_neto_display.short_description = "Beneficio Neto"

    def margen_display(self, obj):
        """Margen porcentual con colores"""
        margen = obj.margen_porcentual
        if margen >= 30:
            color = 'darkgreen'
        elif margen >= 20:
            color = 'green'
        elif margen >= 10:
            color = 'orange'
        elif margen >= 0:
            color = 'red'
        else:
            color = 'darkred'

        return format_html(
            '<span style="color: {}; font-weight: bold;">{:.1f}%</span>',
            color, margen
        )
    margen_display.short_description = "Margen %"

    def rentabilidad_display(self, obj):
        """Categoría de rentabilidad con colores"""
        categoria = obj.rentabilidad_categoria
        colores = {
            'EXCELENTE': 'darkgreen',
            'BUENA': 'green',
            'REGULAR': 'orange',
            'BAJA': 'red',
            'PÉRDIDA': 'darkred'
        }
        iconos = {
            'EXCELENTE': '🚀',
            'BUENA': '✅',
            'REGULAR': '⚠️',
            'BAJA': '❌',
            'PÉRDIDA': '💸'
        }

        return format_html(
            '<span style="color: {}; font-weight: bold;">{} {}</span>',
            colores.get(categoria, 'black'), iconos.get(categoria, ''), categoria
        )
    rentabilidad_display.short_description = "Rentabilidad"

    def analisis_costos(self, obj):
        """Análisis detallado de costos"""
        if not obj.pk:
            return "Guardar primero para ver análisis"

        # Convertir valores a float para evitar SafeString en f-strings
        monto_bruto = float(obj.monto_venta_bruto)
        costo_flete = float(obj.costo_flete)
        costo_procesamiento = float(obj.costo_procesamiento)
        costo_insumos = float(obj.costo_insumos)
        costos_total = float(obj.costos_intrínsecos_total)
        beneficio_neto = float(obj.beneficio_neto)

        # Cálculos de porcentajes
        porc_flete = (costo_flete / monto_bruto * 100) if monto_bruto > 0 else 0
        porc_procesamiento = (costo_procesamiento / monto_bruto * 100) if monto_bruto > 0 else 0
        porc_insumos = (costo_insumos / monto_bruto * 100) if monto_bruto > 0 else 0
        porc_beneficio = float(obj.margen_porcentual)

        html = f'''
        <div style="background: #f8f9fa; padding: 15px; border-radius: 5px;">
            <h4 style="margin-top: 0;">📊 Análisis Costo-Beneficio Detallado</h4>

            <div style="margin-bottom: 15px;">
                <h5>💰 Desglose Financiero:</h5>
                <table style="width: 100%; border-collapse: collapse; background: white;">
                    <tr style="background: #e9ecef;">
                        <th style="padding: 8px; text-align: left;">Concepto</th>
                        <th style="padding: 8px; text-align: right;">Monto</th>
                        <th style="padding: 8px; text-align: right;">% del Total</th>
                    </tr>
                    <tr>
                        <td style="padding: 8px; background: #d4edda;">💵 Monto Bruto</td>
                        <td style="padding: 8px; text-align: right; background: #d4edda;">S/ {monto_bruto:.2f}</td>
                        <td style="padding: 8px; text-align: right; background: #d4edda;">100.0%</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px;">🚛 Costo Flete</td>
                        <td style="padding: 8px; text-align: right;">S/ {costo_flete:.2f}</td>
                        <td style="padding: 8px; text-align: right;">{porc_flete:.1f}%</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px;">⚙️ Costo Procesamiento</td>
                        <td style="padding: 8px; text-align: right;">S/ {costo_procesamiento:.2f}</td>
                        <td style="padding: 8px; text-align: right;">{porc_procesamiento:.1f}%</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px;">🛠️ Costo Insumos</td>
                        <td style="padding: 8px; text-align: right;">S/ {costo_insumos:.2f}</td>
                        <td style="padding: 8px; text-align: right;">{porc_insumos:.1f}%</td>
                    </tr>
                    <tr style="background: #f8d7da;">
                        <td style="padding: 8px; font-weight: bold;">📉 Total Costos</td>
                        <td style="padding: 8px; text-align: right; font-weight: bold;">S/ {costos_total:.2f}</td>
                        <td style="padding: 8px; text-align: right; font-weight: bold;">{porc_flete + porc_procesamiento + porc_insumos:.1f}%</td>
                    </tr>
                    <tr style="background: {'#d4edda' if beneficio_neto > 0 else '#f8d7da'};">
                        <td style="padding: 8px; font-weight: bold;">💎 Beneficio Neto</td>
                        <td style="padding: 8px; text-align: right; font-weight: bold;">S/ {beneficio_neto:.2f}</td>
                        <td style="padding: 8px; text-align: right; font-weight: bold;">{porc_beneficio:.1f}%</td>
                    </tr>
                </table>
            </div>

            <div style="background: {'#d4edda' if obj.beneficio_neto > 0 else '#f8d7da'}; padding: 10px; border-radius: 3px;">
                <strong>🎯 Evaluación: {obj.rentabilidad_categoria}</strong><br>
                {"✅ Venta altamente rentable" if porc_beneficio >= 30 else
                 "✅ Venta rentable" if porc_beneficio >= 20 else
                 "⚠️ Venta con rentabilidad regular" if porc_beneficio >= 10 else
                 "❌ Venta con baja rentabilidad" if porc_beneficio >= 0 else
                 "💸 Venta con pérdidas"}
            </div>
        </div>
        '''
        return mark_safe(html)
    analisis_costos.short_description = "Análisis Detallado"

    def save_model(self, request, obj, form, change):
        """Asignar created_by automáticamente"""
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
