import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from database.db_manager import get_connection

class ExportadorExcel:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def exportar_plan_mensual(self, id_atleta: int, ruta_salida: str) -> str:
        conn = get_connection(self.db_path)
        cur = conn.cursor()

        cur.execute("SELECT * FROM atletas WHERE id_atleta = ?", (id_atleta,))
        atleta = cur.fetchone()

        cur.execute("""
            SELECT * FROM planes_mensuales 
            WHERE id_atleta = ? ORDER BY id_plan DESC LIMIT 1
        """, (id_atleta,))
        plan = cur.fetchone()

        if not atleta or not plan:
            conn.close()
            raise ValueError("El atleta seleccionado no tiene un plan mensual activo.")

        cur.execute("""
            SELECT 
                sp.numero_semana, sp.enfoque_semanal,
                s.fecha_programada, s.nombre_sesion, s.metodo_aplicado,
                e.nombre AS ejercicio, pe.series_plan, pe.reps_plan,
                pe.intensidad_plan, pe.carga_kg_sugerida, pe.descanso_seg,
                pe.notas_metodo, pe.series_real, pe.reps_real, pe.carga_kg_real
            FROM prescripcion_ejercicios pe
            JOIN sesiones s ON pe.id_sesion = s.id_sesion
            JOIN semanas_plan sp ON s.id_semana = sp.id_semana
            JOIN ejercicios e ON pe.id_ejercicio = e.id_ejercicio
            WHERE sp.id_plan = ?
            ORDER BY sp.numero_semana ASC, s.fecha_programada ASC, pe.orden ASC
        """, (plan["id_plan"],))
        filas = cur.fetchall()
        conn.close()

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Planificacion_Mensual"

        headers = [
            "Semana", "Enfoque Semanal", "Fecha", "Sesión", "Método",
            "Ejercicio", "Series", "Reps", "Intensidad", "Carga Sug. (kg)",
            "Descanso (s)", "Notas Método", "Series Real", "Reps Real", "Carga Real (kg)"
        ]
        ws.append(headers)
        for item in filas:
            ws.append([
                f"Sem {item['numero_semana']}", item["enfoque_semanal"],
                item["fecha_programada"], item["nombre_sesion"], item["metodo_aplicado"],
                item["ejercicio"], item["series_plan"], item["reps_plan"],
                item["intensidad_plan"], item["carga_kg_sugerida"] or "-",
                item["descanso_seg"], item["notas_metodo"],
                item["series_real"] or "", item["reps_real"] or "", item["carga_kg_real"] or ""
            ])

        wb.save(ruta_salida)
        return ruta_salida
