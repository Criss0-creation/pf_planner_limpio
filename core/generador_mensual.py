from datetime import datetime, timedelta
from database.db_manager import get_connection

class GeneradorMensual:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def crear_plan_mensual(
        self,
        id_atleta: int,
        titulo_mes: str,
        fecha_inicio_str: str,
        modelo: str,
        metodo: str,
        semanas: int = 4
    ) -> int:
        conn = get_connection(self.db_path)
        cur = conn.cursor()

        cur.execute("SELECT * FROM atletas WHERE id_atleta = ?", (id_atleta,))
        atleta = cur.fetchone()
        dias_semana = atleta["dias_semana"]

        rms_atleta = self._obtener_ultimos_1rm(cur, id_atleta)

        cur.execute("""
            INSERT INTO planes_mensuales (
                id_atleta, titulo_mes, fecha_inicio, semanas_duracion,
                modelo_periodizacion, metodo_entrenamiento
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (id_atleta, titulo_mes, fecha_inicio_str, semanas, modelo, metodo))
        id_plan = cur.lastrowid

        estructura_semanas = self._configurar_semanas(modelo, metodo, semanas)
        fecha_base = datetime.strptime(fecha_inicio_str, "%Y-%m-%d")

        for sem_data in estructura_semanas:
            num_sem = sem_data["semana"]
            cur.execute("""
                INSERT INTO semanas_plan (
                    id_plan, numero_semana, enfoque_semanal,
                    volumen_relativo, intensidad_relativa
                ) VALUES (?, ?, ?, ?, ?)
            """, (id_plan, num_sem, sem_data["enfoque"], sem_data["vol"], sem_data["int"]))
            id_semana = cur.lastrowid

            inicio_sem = fecha_base + timedelta(weeks=num_sem - 1)
            self._generar_sesiones_semana(
                cur=cur,
                id_semana=id_semana,
                inicio_sem=inicio_sem,
                dias_semana=dias_semana,
                metodo=metodo,
                vol_rel=sem_data["vol"],
                int_rel=sem_data["int"],
                rms_atleta=rms_atleta
            )

        conn.commit()
        conn.close()
        return id_plan

    def _obtener_ultimos_1rm(self, cur, id_atleta: int) -> dict:
        cur.execute("""
            SELECT ejercicio, rm_estimado FROM registros_1rm
            WHERE id_atleta = ? ORDER BY id_registro ASC
        """, (id_atleta,))
        return {row["ejercicio"]: row["rm_estimado"] for row in cur.fetchall()}

    def _configurar_semanas(self, modelo: str, metodo: str, semanas: int) -> list:
        if "Tapering" in metodo:
            return [
                {"semana": 1, "enfoque": "Tapering - Reducción Inicial", "vol": 0.75, "int": 0.88},
                {"semana": 2, "enfoque": "Tapering - Descarga Media", "vol": 0.60, "int": 0.90},
                {"semana": 3, "enfoque": "Tapering - Activación Neural", "vol": 0.45, "int": 0.92},
                {"semana": 4, "enfoque": "Tapering - Puesta a Punto / Competición", "vol": 0.35, "int": 0.85},
            ][:semanas]

        if modelo == "ATR":
            return [
                {"semana": 1, "enfoque": "Acumulación (Base)", "vol": 0.90, "int": 0.72},
                {"semana": 2, "enfoque": "Acumulación (Impacto)", "vol": 1.00, "int": 0.78},
                {"semana": 3, "enfoque": "Transformación (Específico)", "vol": 0.75, "int": 0.86},
                {"semana": 4, "enfoque": "Realización (Descarga/Pico)", "vol": 0.55, "int": 0.92},
            ][:semanas]
        elif modelo == "Pendular":
            return [
                {"semana": 1, "enfoque": "Péndulo Base (Volumen)", "vol": 0.95, "int": 0.70},
                {"semana": 2, "enfoque": "Péndulo Específico (Intensidad)", "vol": 0.70, "int": 0.85},
                {"semana": 3, "enfoque": "Péndulo Base (Ajuste)", "vol": 0.85, "int": 0.75},
                {"semana": 4, "enfoque": "Péndulo Competitivo (Realización)", "vol": 0.55, "int": 0.90},
            ][:semanas]
        else:
            return [
                {"semana": 1, "enfoque": "Ondulación - Volumen Moderado", "vol": 0.85, "int": 0.75},
                {"semana": 2, "enfoque": "Ondulación - Alta Intensidad", "vol": 0.70, "int": 0.88},
                {"semana": 3, "enfoque": "Ondulación - Sobrecarga Máxima", "vol": 1.00, "int": 0.80},
                {"semana": 4, "enfoque": "Ondulación - Descarga", "vol": 0.55, "int": 0.82},
            ][:semanas]

    def _generar_sesiones_semana(self, cur, id_semana: int, inicio_sem: datetime,
                                 dias_semana: int, metodo: str, vol_rel: float,
                                 int_rel: float, rms_atleta: dict):
        if dias_semana <= 3:
            esquema = [
                ("Día 1 - Full Body A", ["DOM_RODILLA", "EMPUJE_H", "TRACCION_V", "CORE"]),
                ("Día 2 - Full Body B", ["BISAGRA_CADERA", "EMPUJE_V", "TRACCION_H", "CORE"]),
                ("Día 3 - Full Body C", ["DOM_RODILLA", "BISAGRA_CADERA", "EMPUJE_H", "TRACCION_H"])
            ][:dias_semana]
        else:
            esquema = [
                ("Día 1 - Tren Superior Fuerza", ["EMPUJE_H", "TRACCION_V", "EMPUJE_V", "TRACCION_H"]),
                ("Día 2 - Tren Inferior Fuerza", ["DOM_RODILLA", "BISAGRA_CADERA", "CORE"]),
                ("Día 3 - Tren Superior Potencia", ["EMPUJE_H", "TRACCION_H", "EMPUJE_V", "TRACCION_V"]),
                ("Día 4 - Tren Inferior Potencia", ["BISAGRA_CADERA", "DOM_RODILLA", "CORE"])
            ][:dias_semana]

        paso_dias = 2 if dias_semana <= 3 else 1

        for idx, (nombre_ses, patrones) in enumerate(esquema):
            fecha_ses = inicio_sem + timedelta(days=idx * paso_dias)
            cur.execute("""
                INSERT INTO sesiones (id_semana, fecha_programada, nombre_sesion, metodo_aplicado)
                VALUES (?, ?, ?, ?)
            """, (id_semana, fecha_ses.strftime("%Y-%m-%d"), nombre_ses, metodo))
            id_sesion = cur.lastrowid

            orden_ej = 1
            for patron in patrones:
                cur.execute("""
                    SELECT * FROM ejercicios 
                    WHERE patron_movimiento = ?
                    ORDER BY RANDOM() LIMIT 1
                """, (patron,))
                ej = cur.fetchone()
                if not ej:
                    continue

                dosificacion = self._dosificar_ejercicio(
                    ej["nombre"], patron, metodo, vol_rel, int_rel, rms_atleta
                )

                cur.execute("""
                    INSERT INTO prescripcion_ejercicios (
                        id_sesion, id_ejercicio, orden, series_plan, reps_plan,
                        intensidad_plan, carga_kg_sugerida, descanso_seg, notas_metodo
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    id_sesion, ej["id_ejercicio"], orden_ej,
                    dosificacion["series"], dosificacion["reps"], dosificacion["intensidad"],
                    dosificacion["carga_kg"], dosificacion["descanso"], dosificacion["nota"]
                ))
                orden_ej += 1

    def _dosificar_ejercicio(self, nombre_ej: str, patron: str, metodo: str,
                             vol_rel: float, int_rel: float, rms_atleta: dict) -> dict:
        if patron == "CORE":
            return {
                "series": 3, "reps": "30-40 seg / 10 lado",
                "intensidad": "Control Motor", "carga_kg": 0.0,
                "descanso": 60, "nota": "Estabilidad Central"
            }

        pct_entero = int(int_rel * 100)
        series = max(2, round(4 * vol_rel))
        reps_txt = "3-5" if int_rel >= 0.85 else ("8-12" if "Hipertrofia" in metodo else "6")
        descanso = 180 if int_rel >= 0.85 else 120
        carga_kg = self._calcular_kg_desde_1rm(nombre_ej, int_rel, rms_atleta)

        return {
            "series": series, "reps": reps_txt,
            "intensidad": f"{pct_entero}% 1RM", "carga_kg": carga_kg,
            "descanso": descanso, "nota": metodo
        }

    def _calcular_kg_desde_1rm(self, nombre_ejercicio: str, int_rel: float, rms: dict) -> float:
        for clave_rm, valor_rm in rms.items():
            if clave_rm.lower() in nombre_ejercicio.lower():
                return round((valor_rm * int_rel) / 2.5) * 2.5
        return 0.0
