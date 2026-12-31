import io
from collections import defaultdict
from html import escape
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

BASE_DIR = Path(__file__).resolve().parent.parent
LOGO_EQUIPO_DEFAULT = BASE_DIR / "assets" / "logo_equipo.png"


def _resolver_logo(logo_path=None):
    if logo_path is not None:
        p = Path(logo_path)
        if p.exists():
            return p
    if LOGO_EQUIPO_DEFAULT.exists():
        return LOGO_EQUIPO_DEFAULT
    return None


def _construir_header_equipo(
    styles,
    titulo_doc: str,
    subtitulo_doc: str = "",
    firma_equipo: str = "C&C · Ciencia y Entrenamiento",
    logo_path=None,
):
    estilo_firma = ParagraphStyle(
        "FirmaEquipo",
        parent=styles["Normal"],
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#0F766E"),
        spaceAfter=2,
    )
    estilo_titulo = ParagraphStyle(
        "TituloDoc",
        parent=styles["Heading1"],
        fontSize=15,
        leading=19,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=2,
    )
    estilo_sub = ParagraphStyle(
        "SubDoc",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#475569"),
    )

    texto_der = [
        Paragraph(f"<b>{escape(firma_equipo)}</b>", estilo_firma),
        Paragraph(escape(titulo_doc), estilo_titulo),
    ]
    if subtitulo_doc:
        texto_der.append(Paragraph(escape(subtitulo_doc), estilo_sub))

    logo_real = _resolver_logo(logo_path)
    if logo_real is not None:
        img = RLImage(str(logo_real), width=0.68 * inch, height=0.68 * inch)
        img.hAlign = "CENTER"

        # Pastilla oscura para que los logos blancos resalten sobre fondo blanco
        caja_logo = Table([[img]], colWidths=[0.84 * inch], rowHeights=[0.84 * inch])
        caja_logo.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0F172A")),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )

        tabla_header = Table([[caja_logo, texto_der]], colWidths=[0.98 * inch, None])
        tabla_header.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                    ("LINEBELOW", (0, 0), (-1, 0), 1.5, colors.HexColor("#10B981")),
                ]
            )
        )
        return [tabla_header, Spacer(1, 12)]

    return [
        Paragraph(f"<b>{escape(firma_equipo)}</b>", estilo_firma),
        Paragraph(escape(titulo_doc), estilo_titulo),
        Spacer(1, 10),
    ]


def _dibujar_pie_pagina(canvas, doc, firma_equipo: str):
    canvas.saveState()
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(colors.HexColor("#64748B"))

    ancho, _ = letter
    margen_x = doc.leftMargin
    y = 0.48 * inch

    canvas.drawString(margen_x, y, f"Plan elaborado por {firma_equipo}")
    canvas.drawRightString(
        ancho - doc.rightMargin, y, f"Página {canvas.getPageNumber()}"
    )
    canvas.restoreState()


def exportar_sesion_supabase_pdf(
    salida_pdf,
    atleta: dict,
    plan: dict,
    semana: int,
    dia: str,
    filas: list,
    firma_equipo: str = "C&C · Ciencia y Entrenamiento",
    logo_path=None,
):
    """Genera un PDF visual y agrupado por día para el deportista, sin columna Estado."""
    firma_limpia = (firma_equipo or "C&C · Ciencia y Entrenamiento").strip()
    atleta_nombre = (atleta.get("nombre") or "Atleta").strip()
    nombre_plan = (plan.get("nombre_plan") or "Plan").strip()
    modelo_plan = (plan.get("modelo") or "").strip()

    subtitulo = (
        f"Plan: {nombre_plan}"
        + (f" ({modelo_plan})" if modelo_plan else "")
        + f"  |  Semana {semana}"
        + (f"  |  Sesión: {dia}" if dia != "Todas" else "  |  Semana completa")
    )

    doc = SimpleDocTemplate(
        salida_pdf,
        pagesize=letter,
        leftMargin=0.55 * inch,
        rightMargin=0.55 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.75 * inch,
    )
    styles = getSampleStyleSheet()

    story = []
    story.extend(
        _construir_header_equipo(
            styles=styles,
            titulo_doc=f"Plan de Entrenamiento — {atleta_nombre}",
            subtitulo_doc=subtitulo,
            firma_equipo=firma_limpia,
            logo_path=logo_path,
        )
    )

    estilo_dia = ParagraphStyle(
        "BannerDia",
        parent=styles["Heading2"],
        fontSize=10.5,
        leading=13,
        textColor=colors.white,
    )
    estilo_head = ParagraphStyle(
        "HeadPDF",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#0F172A"),
    )
    estilo_celda = ParagraphStyle(
        "CeldaPDF",
        parent=styles["Normal"],
        fontSize=8.8,
        leading=11.5,
        textColor=colors.HexColor("#0F172A"),
    )
    estilo_ej = ParagraphStyle(
        "EjPDF",
        parent=styles["Normal"],
        fontSize=9,
        leading=11.5,
        textColor=colors.HexColor("#0F172A"),
    )

    # Agrupar por día respetando orden alfabético ("Día 1", "Día 2", "Día 3"...)
    grupos = defaultdict(list)
    for f in filas:
        clave_dia = (f.get("dia") or "Sin día").strip()
        grupos[clave_dia].append(f)

    # Ancho útil total = 8.5 - 1.1 = 7.4 inches
    anchos = [
        2.35 * inch,  # Ejercicio
        0.65 * inch,  # Series
        0.75 * inch,  # Reps
        1.00 * inch,  # Carga
        0.75 * inch,  # RPE/RIR
        1.90 * inch,  # Pausa / Indicaciones
    ]

    for clave_dia in sorted(grupos.keys()):
        bloque = []

        # Banner de día
        banner = Table(
            [[Paragraph(f"<b>{escape(clave_dia.upper())}</b>", estilo_dia)]],
            colWidths=[7.4 * inch],
        )
        banner.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0F766E")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        bloque.append(banner)

        encabezados = [
            Paragraph("<b>Ejercicio</b>", estilo_head),
            Paragraph("<b>Series</b>", estilo_head),
            Paragraph("<b>Reps</b>", estilo_head),
            Paragraph("<b>Carga</b>", estilo_head),
            Paragraph("<b>RPE/RIR</b>", estilo_head),
            Paragraph("<b>Pausa / Indicaciones</b>", estilo_head),
        ]

        data = [encabezados]
        for f in grupos[clave_dia]:
            data.append(
                [
                    Paragraph(f"<b>{escape(str(f.get('ejercicio') or ''))}</b>", estilo_ej),
                    Paragraph(escape(str(f.get("series") or "-")), estilo_celda),
                    Paragraph(escape(str(f.get("reps") or "-")), estilo_celda),
                    Paragraph(escape(str(f.get("carga") or "-")), estilo_celda),
                    Paragraph(escape(str(f.get("rpe_rir") or "-")), estilo_celda),
                    Paragraph(escape(str(f.get("notas") or "-")), estilo_celda),
                ]
            )

        tabla = Table(data, colWidths=anchos, repeatRows=1, splitByRow=0)
        tabla.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ALIGN", (1, 0), (4, -1), "CENTER"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        bloque.append(tabla)
        bloque.append(Spacer(1, 14))

        story.append(KeepTogether(bloque))

    estilo_cierre = ParagraphStyle(
        "CierrePDF",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#334155"),
    )
    story.append(Paragraph(f"<b>Firma técnica:</b> {escape(firma_limpia)}", estilo_cierre))

    def _on_page(canvas, d):
        _dibujar_pie_pagina(canvas, d, firma_limpia)

    doc.build(story, onFirstPage=_on_page, onLaterPages=_on_page)

    if isinstance(salida_pdf, io.BytesIO):
        salida_pdf.seek(0)
    return salida_pdf
