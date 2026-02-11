"""
Generación de reportes PDF para Operación Minera
"""
from django.http import HttpResponse
from django.contrib.admin.views.decorators import staff_member_required
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from datetime import datetime, timedelta
from django.db.models import Sum, Avg
from apps.operacion_minera.models import OperacionDiaria, Cuadrilla, Veta


@staff_member_required
def reporte_produccion_diaria_pdf(request):
    """
    Genera reporte PDF de producción diaria
    """
    # Obtener fecha del request o usar hoy
    fecha_str = request.GET.get('fecha')
    if fecha_str:
        try:
            fecha = datetime.strptime(fecha_str, '%Y-%m-%d').date()
        except ValueError:
            fecha = datetime.now().date()
    else:
        fecha = datetime.now().date()

    # Crear el PDF
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="produccion_diaria_{fecha}.pdf"'

    # Crear documento
    doc = SimpleDocTemplate(response, pagesize=letter)
    elements = []

    # Estilos
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        textColor=colors.HexColor('#417690'),
        spaceAfter=30,
        alignment=TA_CENTER
    )
    subtitle_style = ParagraphStyle(
        'CustomSubtitle',
        parent=styles['Heading2'],
        fontSize=12,
        textColor=colors.grey,
        spaceAfter=10,
        alignment=TA_CENTER
    )

    # Título
    title = Paragraph(f"Reporte de Producción Diaria", title_style)
    subtitle = Paragraph(f"Fecha: {fecha.strftime('%d/%m/%Y')}", subtitle_style)
    elements.append(title)
    elements.append(subtitle)
    elements.append(Spacer(1, 0.3*inch))

    # Obtener operaciones del día
    operaciones = OperacionDiaria.objects.filter(fecha=fecha).select_related(
        'cuadrilla', 'frente_trabajo', 'veta'
    )

    if not operaciones.exists():
        no_data = Paragraph(
            "No se registraron operaciones en esta fecha",
            styles['Normal']
        )
        elements.append(no_data)
    else:
        # Resumen general
        resumen = operaciones.aggregate(
            total_mineral=Sum('toneladas_mineral'),
            total_desmonte=Sum('toneladas_desmonte'),
            total_avance=Sum('avance_metros_lineales'),
            ley_oro_prom=Avg('ley_oro_gpt'),
            ley_plata_prom=Avg('ley_plata_gpt')
        )

        # Tabla de resumen
        resumen_data = [
            ['Concepto', 'Valor'],
            ['Total Mineral (TN)', f"{resumen['total_mineral'] or 0:.2f}"],
            ['Total Desmonte (TN)', f"{resumen['total_desmonte'] or 0:.2f}"],
            ['Total Avance (m)', f"{resumen['total_avance'] or 0:.2f}"],
            ['Ley Au Promedio (g/TN)', f"{resumen['ley_oro_prom'] or 0:.3f}"],
            ['Ley Ag Promedio (g/TN)', f"{resumen['ley_plata_prom'] or 0:.3f}"],
            ['Operaciones Registradas', str(operaciones.count())],
        ]

        resumen_table = Table(resumen_data, colWidths=[3*inch, 2*inch])
        resumen_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#417690')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(resumen_table)
        elements.append(Spacer(1, 0.5*inch))

        # Título de detalle
        detalle_title = Paragraph("Detalle de Operaciones", styles['Heading2'])
        elements.append(detalle_title)
        elements.append(Spacer(1, 0.2*inch))

        # Tabla de operaciones
        data = [['Cuadrilla', 'Frente', 'Veta', 'Mineral (TN)', 'Desmonte (TN)', 'Avance (m)']]

        for op in operaciones:
            data.append([
                op.cuadrilla.codigo,
                op.frente_trabajo.codigo,
                op.veta.codigo if op.veta else 'CRUCERO',
                f"{op.toneladas_mineral:.2f}",
                f"{op.toneladas_desmonte:.2f}",
                f"{op.avance_metros_lineales:.2f}",
            ])

        table = Table(data, colWidths=[1*inch, 1*inch, 1*inch, 1.2*inch, 1.2*inch, 1*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#417690')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(table)

    # Pie de página
    elements.append(Spacer(1, 0.5*inch))
    footer_text = f"Generado el {datetime.now().strftime('%d/%m/%Y %H:%M')} - MinERP"
    footer = Paragraph(footer_text, ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=8,
        textColor=colors.grey,
        alignment=TA_RIGHT
    ))
    elements.append(footer)

    # Construir PDF
    doc.build(elements)
    return response


@staff_member_required
def reporte_produccion_mensual_pdf(request):
    """
    Genera reporte PDF de producción mensual
    """
    # Obtener mes y año del request o usar mes actual
    mes = int(request.GET.get('mes', datetime.now().month))
    ano = int(request.GET.get('ano', datetime.now().year))

    # Calcular rango de fechas
    from calendar import monthrange
    primer_dia = datetime(ano, mes, 1).date()
    ultimo_dia = datetime(ano, mes, monthrange(ano, mes)[1]).date()

    # Crear el PDF
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="produccion_mensual_{mes:02d}_{ano}.pdf"'

    # Crear documento
    doc = SimpleDocTemplate(response, pagesize=A4)
    elements = []

    # Estilos
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        textColor=colors.HexColor('#417690'),
        spaceAfter=30,
        alignment=TA_CENTER
    )

    # Título
    meses = ['','Enero','Febrero','Marzo','Abril','Mayo','Junio',
             'Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre']
    title = Paragraph(f"Reporte de Producción Mensual<br/>{meses[mes]} {ano}", title_style)
    elements.append(title)
    elements.append(Spacer(1, 0.3*inch))

    # Obtener operaciones del mes
    operaciones = OperacionDiaria.objects.filter(
        fecha__gte=primer_dia,
        fecha__lte=ultimo_dia
    )

    if not operaciones.exists():
        no_data = Paragraph("No se registraron operaciones en este mes", styles['Normal'])
        elements.append(no_data)
    else:
        # Resumen general del mes
        resumen = operaciones.aggregate(
            total_mineral=Sum('toneladas_mineral'),
            total_desmonte=Sum('toneladas_desmonte'),
            total_avance=Sum('avance_metros_lineales'),
        )

        resumen_data = [
            ['Concepto', 'Valor'],
            ['Total Mineral (TN)', f"{resumen['total_mineral'] or 0:.2f}"],
            ['Total Desmonte (TN)', f"{resumen['total_desmonte'] or 0:.2f}"],
            ['Total Avance (m)', f"{resumen['total_avance'] or 0:.2f}"],
            ['Operaciones Registradas', str(operaciones.count())],
            ['Días Operativos', str(operaciones.values('fecha').distinct().count())],
        ]

        resumen_table = Table(resumen_data, colWidths=[3*inch, 2*inch])
        resumen_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#417690')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(resumen_table)
        elements.append(Spacer(1, 0.5*inch))

        # Producción por Veta
        vetas_title = Paragraph("Producción por Veta", styles['Heading2'])
        elements.append(vetas_title)
        elements.append(Spacer(1, 0.2*inch))

        prod_vetas = operaciones.filter(veta__isnull=False).values(
            'veta__codigo', 'veta__nombre'
        ).annotate(
            total_mineral=Sum('toneladas_mineral'),
            total_avance=Sum('avance_metros_lineales')
        ).order_by('-total_mineral')

        vetas_data = [['Veta', 'Mineral (TN)', 'Avance (m)']]
        for veta in prod_vetas:
            vetas_data.append([
                veta['veta__codigo'],
                f"{veta['total_mineral']:.2f}",
                f"{veta['total_avance']:.2f}",
            ])

        vetas_table = Table(vetas_data, colWidths=[2*inch, 1.5*inch, 1.5*inch])
        vetas_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#417690')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(vetas_table)

    # Pie de página
    elements.append(Spacer(1, 0.5*inch))
    footer = Paragraph(
        f"Generado el {datetime.now().strftime('%d/%m/%Y %H:%M')} - MinERP",
        ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8,
                      textColor=colors.grey, alignment=TA_RIGHT)
    )
    elements.append(footer)

    # Construir PDF
    doc.build(elements)
    return response
