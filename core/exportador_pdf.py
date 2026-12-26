import os
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from database.db_manager import get_connection, resolver_ruta_imagen

def exportar_sesion_pdf(db_path: str, id_sesion: int, ruta_salida: str) -> str:
    conn = get_connection(db_path)
    cur = conn.cursor()

    cur.execute("""
        SELECT s.*, pm.titulo_mes, a.nombre AS atleta_nombre
        FROM sesiones s
        JOIN semanas_plan sp ON s.id_semana = sp.id_semana
        JOIN planes_mensuales pm ON sp.id_plan = pm.id_plan
        JOIN atletas a ON pm.id_atleta = a.id_atleta
        WHERE s.id_sesion = ?
    """, (id_sesion,))
    ses = cur.fetchone()

    cur.execute("""
        SELECT pe.*, e.nombre, e.ejecucion, e.errores_frecuentes, e.imagen_path
        FROM prescripcion_ejercicios pe
        JOIN ejercicios e ON pe.id_ejercicio = e.id_ejercicio
        WHERE pe.id_sesion = ?
        ORDER BY pe.orden ASC
    """, (id_sesion,))
    ejercicios = cur.fetchall()
    conn.close()

    doc = SimpleDocTemplate(ruta_salida, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    estilo_titulo = ParagraphStyle("Titulo", parent=styles["Heading1"], textColor=colors.HexColor("#0F172A"), spaceAfter=4)
    estilo_sub = ParagraphStyle("Sub", parent=styles["Normal"], textColor=colors.HexColor("#475569"), spaceAfter=14)
    estilo_ej = ParagraphStyle("Ej", parent=styles["Heading3"], textColor=colors.HexColor("#1D4ED8"), spaceBefore=8, spaceAfter=2)
    estilo_txt = ParagraphStyle("Txt", parent=styles["Normal"], fontSize=9, leading=12)

    elementos = [
        Paragraph(f"Pauta de Entrenamiento — {ses['nombre_sesion']}", estilo_titulo),
        Paragraph(
            f"<b>Atleta:</b> {ses['atleta_nombre']} &nbsp;|&nbsp; "
            f"<b>Fecha:</b> {ses['fecha_programada']} &nbsp;|&nbsp; "
            f"<b>Método:</b> {ses['metodo_aplicado']}",
            estilo_sub
        )
    ]

    for ej in ejercicios:
        elementos.append(Paragraph(f"{ej['orden']}. {ej['nombre']}", estilo_ej))

        datos_tabla = [[
            f"Series: {ej['series_plan']}",
            f"Reps: {ej['reps_plan']}",
            f"Intensidad: {ej['intensidad_plan']}",
            f"Descanso: {ej['descanso_seg']} s"
        ]]
        tabla = Table(datos_tabla, colWidths=[110, 120, 180, 110])
        tabla.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#E2E8F0")),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#0F172A")),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ]))
        elementos.append(tabla)
        elementos.append(Spacer(1, 6))

        ruta_img = resolver_ruta_imagen(ej["imagen_path"] or "")
        desc_html = ""
        if ej["ejecucion"]:
            desc_html += f"<b>Ejecución:</b> {ej['ejecucion']}<br/>"
        if ej["errores_frecuentes"]:
            desc_html += f"<b>Errores a evitar:</b> {ej['errores_frecuentes']}"
        if not desc_html:
            desc_html = "Sin descripción técnica adicional."

        if ruta_img and os.path.isfile(ruta_img):
            img = RLImage(ruta_img, width=110, height=80, kind="proportional")
            fila_detalle = Table([[img, Paragraph(desc_html, estilo_txt)]], colWidths=[125, 395])
            fila_detalle.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
            elementos.append(fila_detalle)
        else:
            elementos.append(Paragraph(desc_html, estilo_txt))

        elementos.append(Spacer(1, 10))

    doc.build(elementos)
    return ruta_salida