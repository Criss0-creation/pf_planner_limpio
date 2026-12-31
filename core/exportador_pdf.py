import io
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

BASE_DIR = Path(__file__).resolve().parent.parent
LOGO_EQUIPO_DEFAULT = BASE_DIR / "assets" / "logo_equipo.png"


def _resolver_logo(logo_path=None) -> Path | None:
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
        Paragraph(f"<b>{firma_equipo}</b>", estilo_firma),
        Paragraph(titulo_doc, estilo_titulo),
    ]
    if subtitulo_doc:
        texto_der.append(Paragraph(subtitulo_doc, estilo_sub))

    logo_real = _resolver_logo(logo_path)
    if logo_real is not None:
        img = RLImage(str(logo_real), width=0.75 * inch, height=0.75 * inch)
        img.hAlign = "LEFT"
        tabla_header = Table([[img, texto_der]], colWidths=[0.95 * inch, None])
        tabla_header.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ("LINEBELOW", (0, 0), (-1, 0), 1.2, colors.HexColor("#10B981")),
                ]
            )
        )
        return [tabla_header, Spacer(1, 10)]

    return [
        Paragraph(f"<b>{firma_equipo}</b>", estilo_firma),
        Paragraph(titulo_doc, estilo_titulo),
        Spacer(1, 8),
    ]


def _dibujar_pie_pagina(canvas, doc, firma_equipo: str):
    canvas.saveState()
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(colors.HexColor("#64748B"))

    ancho, _ = letter
    margen_x = doc.leftMargin
    y = 0.55 * inch

    canvas.drawString(margen_x, y, f"Firmado por {firma_equipo}")
    canvas.drawRightString(
        ancho - doc.rightMargin, y, f"Página {canvas.getPageNumber()}"
    )
    canvas.restoreState()


def _formatear_estado(estado_raw: str | None) -> str:
    val = (estado_raw or "pendiente").strip().lower()
    return "Terminada" if val == "terminada" else "Pendiente"


def exportar_sesion_supabase_pdf(
    salida_pdf,
    atleta: dict,
    plan: dict,
    semana: int,
    dia: str,
    filas: list[dict],
    firma_equipo: str = "C&C · Ciencia y Entrenamiento",
    logo_path=None,
):
    """Genera un PDF en memoria (BytesIO) o archivo con logo, firma y tabla de sesiones."""
    firma_limpia = (firma_equipo or "C&C · Ciencia y Entrenamiento").strip()
    atleta_nombre = (atleta.get("nombre") or "Atleta").strip()
    nombre_plan = (plan.get("nombre_plan") or "Plan").strip()
    modelo_plan = (plan.get("modelo") or "").strip()

    estados_dia = {_formatear_estado(f.get("estado")) for f in filas}
    if len(estados_dia) == 1:
        estado_resumen = next(iter(estados_dia))
    elif estados_dia:
        estado_resumen = "Mixto (Pendiente / Terminada)"
    else:
        estado_resumen = "Pendiente"

    subtitulo = (
        f"Plan: {nombre_plan}"
        + (f" ({modelo_plan})" if modelo_plan else "")
        + f" · Semana {semana} · Día: {dia} · Estado: {estado_resumen}"
    )

    doc = SimpleDocTemplate(
        salida_pdf,
        pagesize=letter,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.85 * inch,
    )
    styles = getSampleStyleSheet()

    story = []
    story.extend(
        _construir_header_equipo(
            styles=styles,
            titulo_doc=f"Sesión de Entrenamiento — {atleta_nombre}",
            subtitulo_doc=subtitulo,
            firma_equipo=firma_limpia,
            logo_path=logo_path,
        )
    )

    estilo_celda = ParagraphStyle(
        "CeldaPDF",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#0F172A"),
    )
    estilo_head = ParagraphStyle(
        "HeadPDF",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11,
        textColor=colors.white,
    )

    encabezados = [
        Paragraph("<b>Día</b>", estilo_head),
        Paragraph("<b>Ejercicio</b>", estilo_head),
        Paragraph("<b>Series</b>", estilo_head),
        Paragraph("<b>Reps</b>", estilo_head),
        Paragraph("<b>Carga</b>", estilo_head),
        Paragraph("<b>RPE/RIR</b>", estilo_head),
        Paragraph("<b>Estado</b>", estilo_head),
        Paragraph("<b>Notas</b>", estilo_head),
    ]

    data = [encabezados]
    for f in filas:
        data.append(
            [
                Paragraph(str(f.get("dia") or ""), estilo_celda),
                Paragraph(str(f.get("ejercicio") or ""), estilo_celda),
                Paragraph(str(f.get("series") or ""), estilo_celda),
                Paragraph(str(f.get("reps") or ""), estilo_celda),
                Paragraph(str(f.get("carga") or "-"), estilo_celda),
                Paragraph(str(f.get("rpe_rir") or "-"), estilo_celda),
                Paragraph(_formatear_estado(f.get("estado")), estilo_celda),
                Paragraph(str(f.get("notas") or "-"), estilo_celda),
            ]
        )

    anchos = [
        0.75 * inch,
        1.75 * inch,
        0.55 * inch,
        0.55 * inch,
        0.75 * inch,
        0.75 * inch,
        0.85 * inch,
        1.15 * inch,
    ]
    tabla = Table(data, colWidths=anchos, repeatRows=1)
    tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )

    story.append(tabla)
    story.append(Spacer(1, 16))

    estilo_cierre = ParagraphStyle(
        "CierrePDF",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#334155"),
    )
    story.append(Paragraph(f"<b>Firma técnica:</b> {firma_limpia}", estilo_cierre))

    def _on_page(canvas, d):
        _dibujar_pie_pagina(canvas, d, firma_limpia)

    doc.build(story, onFirstPage=_on_page, onLaterPages=_on_page)

    if isinstance(salida_pdf, io.BytesIO):
        salida_pdf.seek(0)
    return salida_pdf
