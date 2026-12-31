import io
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


def exportar_sesion_supabase_excel(
    salida_xlsx,
    atleta: dict,
    plan: dict,
    semana: int,
    dia: str,
    filas: list,
    firma_equipo: str = "C&C · Ciencia y Entrenamiento",
):
    """Genera un Excel (.xlsx) visual y agrupado por día para el deportista, sin columna Estado."""
    wb = Workbook()
    ws = wb.active
    ws.title = f"Semana {semana}"

    # Ocultar líneas de cuadrícula para un look más limpio tipo ficha
    ws.views.sheetView[0].showGridLines = False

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

    # Paleta y estilos
    fill_oscuro = PatternFill("solid", fgColor="0F172A")
    fill_dia = PatternFill("solid", fgColor="0F766E")
    fill_head = PatternFill("solid", fgColor="E2E8F0")
    fill_zebra = PatternFill("solid", fgColor="F8FAFC")
    fill_blanco = PatternFill("solid", fgColor="FFFFFF")

    borde_fino = Side(style="thin", color="CBD5E1")
    borde_celda = Border(left=borde_fino, right=borde_fino, top=borde_fino, bottom=borde_fino)

    font_firma = Font(name="Calibri", size=10, bold=True, color="10B981")
    font_titulo = Font(name="Calibri", size=15, bold=True, color="FFFFFF")
    font_sub = Font(name="Calibri", size=10, color="CBD5E1")
    font_dia = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    font_head = Font(name="Calibri", size=10, bold=True, color="0F172A")
    font_ej = Font(name="Calibri", size=10, bold=True, color="0F172A")
    font_val = Font(name="Calibri", size=10, color="0F172A")
    font_pie = Font(name="Calibri", size=9, italic=True, color="64748B")

    # Anchos de columna (6 columnas: Ejercicio | Series | Reps | Carga | RPE/RIR | Pausa / Indicaciones)
    anchos = [34, 10, 12, 16, 12, 38]
    for idx, ancho in enumerate(anchos, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = ancho

    # --- ENCABEZADO SUPERIOR ---
    ws.merge_cells("A1:F1")
    c1 = ws["A1"]
    c1.value = firma_limpia
    c1.font = font_firma
    c1.fill = fill_oscuro
    c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 22

    ws.merge_cells("A2:F2")
    c2 = ws["A2"]
    c2.value = f"Plan de Entrenamiento — {atleta_nombre}"
    c2.font = font_titulo
    c2.fill = fill_oscuro
    c2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[2].height = 26

    ws.merge_cells("A3:F3")
    c3 = ws["A3"]
    c3.value = subtitulo
    c3.font = font_sub
    c3.fill = fill_oscuro
    c3.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[3].height = 20

    # Separador visual
    fila_actual = 5

    # Agrupar por día respetando orden
    grupos = defaultdict(list)
    for f in filas:
        clave_dia = (f.get("dia") or "Sin día").strip()
        grupos[clave_dia].append(f)

    encabezados = ["Ejercicio", "Series", "Reps", "Carga", "RPE/RIR", "Pausa / Indicaciones"]

    for clave_dia in sorted(grupos.keys()):
        # Banner del día
        ws.merge_cells(start_row=fila_actual, start_column=1, end_row=fila_actual, end_column=6)
        cd = ws.cell(row=fila_actual, column=1, value=clave_dia.upper())
        cd.font = font_dia
        cd.fill = fill_dia
        cd.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[fila_actual].height = 24
        fila_actual += 1

        # Encabezados de la tabla del día
        for col_idx, titulo_col in enumerate(encabezados, start=1):
            ch = ws.cell(row=fila_actual, column=col_idx, value=titulo_col)
            ch.font = font_head
            ch.fill = fill_head
            ch.border = borde_celda
            ch.alignment = Alignment(
                horizontal="left" if col_idx in (1, 6) else "center",
                vertical="center",
            )
        ws.row_dimensions[fila_actual].height = 22
        fila_actual += 1

        # Filas de ejercicios
        for i, f in enumerate(grupos[clave_dia]):
            fill_fila = fill_zebra if i % 2 == 1 else fill_blanco
            valores = [
                str(f.get("ejercicio") or ""),
                str(f.get("series") or "-"),
                str(f.get("reps") or "-"),
                str(f.get("carga") or "-"),
                str(f.get("rpe_rir") or "-"),
                str(f.get("notas") or "-"),
            ]
            for col_idx, val in enumerate(valores, start=1):
                cell = ws.cell(row=fila_actual, column=col_idx, value=val)
                cell.font = font_ej if col_idx == 1 else font_val
                cell.fill = fill_fila
                cell.border = borde_celda
                cell.alignment = Alignment(
                    horizontal="left" if col_idx in (1, 6) else "center",
                    vertical="center",
                    wrap_text=True,
                )
            ws.row_dimensions[fila_actual].height = 24
            fila_actual += 1

        # Espacio entre días
        fila_actual += 1

    # --- FIRMA FINAL ---
    ws.merge_cells(start_row=fila_actual, start_column=1, end_row=fila_actual, end_column=6)
    cp = ws.cell(row=fila_actual, column=1, value=f"Plan elaborado por {firma_limpia}")
    cp.font = font_pie
    cp.alignment = Alignment(horizontal="right", vertical="center")

    # Ajuste básico de impresión (hoja carta, ajustar a 1 página de ancho)
    ws.page_setup.orientation = ws.ORIENTATION_PORTRAIT
    ws.page_setup.paperSize = ws.PAPERSIZE_LETTER
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0

    wb.save(salida_xlsx)
    if isinstance(salida_xlsx, io.BytesIO):
        salida_xlsx.seek(0)
    return salida_xlsx
