import sys
import os
import csv
import shutil
import sqlite3
import openpyxl

def obtener_ruta_base() -> str:
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DB_FILENAME = os.path.join(obtener_ruta_base(), "pf_mensual.db")
ASSETS_EJERCICIOS_DIR = os.path.join(obtener_ruta_base(), "assets", "ejercicios")

def resolver_ruta_imagen(imagen_path: str) -> str:
    if not imagen_path:
        return ""
    ruta_norm = imagen_path.replace("\\", "/").strip()
    if os.path.isabs(ruta_norm) and os.path.isfile(ruta_norm):
        return ruta_norm
    ruta_en_assets = os.path.join(ASSETS_EJERCICIOS_DIR, os.path.basename(ruta_norm))
    if os.path.isfile(ruta_en_assets):
        return ruta_en_assets
    ruta_desde_base = os.path.join(obtener_ruta_base(), ruta_norm)
    if os.path.isfile(ruta_desde_base):
        return ruta_desde_base
    return ""

def get_connection(db_path: str = DB_FILENAME) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def inicializar_bd(db_path: str = DB_FILENAME):
    """Crea las tablas completamente vacías (sin ejercicios base ni atletas demo)."""
    os.makedirs(ASSETS_EJERCICIOS_DIR, exist_ok=True)
    conn = get_connection(db_path)
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS atletas (
            id_atleta INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            edad INTEGER,
            deporte_objetivo TEXT,
            peso_kg REAL,
            estatura_cm REAL,
            imc REAL,
            dias_semana INTEGER DEFAULT 3,
            lesiones_restricciones TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS registros_1rm (
            id_registro INTEGER PRIMARY KEY AUTOINCREMENT,
            id_atleta INTEGER NOT NULL REFERENCES atletas(id_atleta) ON DELETE CASCADE,
            fecha TEXT NOT NULL,
            ejercicio TEXT NOT NULL,
            peso_levantado REAL NOT NULL,
            reps_realizadas INTEGER NOT NULL,
            rm_estimado REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS ejercicios (
            id_ejercicio INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE,
            patron_movimiento TEXT NOT NULL DEFAULT 'ACCESORIO',
            tipo_metodo_sugerido TEXT DEFAULT 'FUERZA',
            grupo_muscular TEXT DEFAULT '',
            equipamiento TEXT DEFAULT '',
            musculos_principales TEXT DEFAULT '',
            ejecucion TEXT DEFAULT '',
            errores_frecuentes TEXT DEFAULT '',
            imagen_path TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS planes_mensuales (
            id_plan INTEGER PRIMARY KEY AUTOINCREMENT,
            id_atleta INTEGER NOT NULL REFERENCES atletas(id_atleta) ON DELETE CASCADE,
            titulo_mes TEXT NOT NULL,
            fecha_inicio TEXT NOT NULL,
            semanas_duracion INTEGER DEFAULT 4,
            modelo_periodizacion TEXT NOT NULL,
            metodo_entrenamiento TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS semanas_plan (
            id_semana INTEGER PRIMARY KEY AUTOINCREMENT,
            id_plan INTEGER NOT NULL REFERENCES planes_mensuales(id_plan) ON DELETE CASCADE,
            numero_semana INTEGER NOT NULL,
            enfoque_semanal TEXT NOT NULL,
            volumen_relativo REAL NOT NULL,
            intensidad_relativa REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS sesiones (
            id_sesion INTEGER PRIMARY KEY AUTOINCREMENT,
            id_semana INTEGER NOT NULL REFERENCES semanas_plan(id_semana) ON DELETE CASCADE,
            fecha_programada TEXT NOT NULL,
            nombre_sesion TEXT NOT NULL,
            metodo_aplicado TEXT NOT NULL,
            estado TEXT DEFAULT 'PENDIENTE',
            rpe_real INTEGER,
            duracion_min INTEGER
        );

        CREATE TABLE IF NOT EXISTS prescripcion_ejercicios (
            id_prescripcion INTEGER PRIMARY KEY AUTOINCREMENT,
            id_sesion INTEGER NOT NULL REFERENCES sesiones(id_sesion) ON DELETE CASCADE,
            id_ejercicio INTEGER NOT NULL REFERENCES ejercicios(id_ejercicio) ON DELETE CASCADE,
            orden INTEGER NOT NULL,
            series_plan INTEGER NOT NULL,
            reps_plan TEXT NOT NULL,
            intensidad_plan TEXT NOT NULL,
            carga_kg_sugerida REAL DEFAULT 0,
            descanso_seg INTEGER DEFAULT 120,
            notas_metodo TEXT DEFAULT '',
            series_real INTEGER,
            reps_real INTEGER,
            carga_kg_real REAL
        );
    """)

    conn.commit()
    conn.close()

def exportar_plantilla_excel(ruta_salida: str):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Ejercicios"

    headers = [
        "nombre",
        "patron_movimiento",
        "tipo_metodo_sugerido",
        "grupo_muscular",
        "equipamiento",
        "musculos_principales",
        "ejecucion",
        "errores_frecuentes",
        "imagen_path"
    ]
    ws.append(headers)

    # Fila de ejemplo (el usuario puede borrarla o reemplazarla)
    ws.append([
        "Sentadilla Trasera con Barra",
        "DOM_RODILLA",
        "FUERZA",
        "Piernas",
        "Barra y discos",
        "Cuádriceps, Glúteo Mayor",
        "Descender controlando la cadera hasta romper el paralelo y subir empujando el suelo.",
        "Valgo de rodilla, despegar talones o redondear zona lumbar.",
        ""
    ])

    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 24

    wb.save(ruta_salida)

def importar_ejercicios_desde_archivo(ruta_archivo: str, db_path: str = DB_FILENAME) -> tuple[int, int]:
    """Importa ejercicios desde Excel (.xlsx) o CSV (.csv) con soporte UTF-8."""
    ext = os.path.splitext(ruta_archivo)[1].lower()
    filas = []

    if ext == ".csv":
        with open(ruta_archivo, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                filas.append({(k or "").strip().lower(): (v or "").strip() for k, v in row.items()})
    elif ext in (".xlsx", ".xlsm"):
        wb = openpyxl.load_workbook(ruta_archivo, data_only=True)
        ws = wb.active
        headers = [str(cell.value or "").strip().lower() for cell in ws[1]]
        for row in ws.iter_rows(min_row=2, values_only=True):
            if not any(row):
                continue
            item = {}
            for idx, h in enumerate(headers):
                if idx < len(row):
                    item[h] = str(row[idx] or "").strip()
            filas.append(item)
    else:
        raise ValueError("Formato no soportado. Usa .xlsx o .csv")

    conn = get_connection(db_path)
    cur = conn.cursor()
    nuevos = 0
    actualizados = 0

    for item in filas:
        nombre = item.get("nombre", "").strip()
        if not nombre:
            continue

        patron = item.get("patron_movimiento", "ACCESORIO").upper() or "ACCESORIO"
        tipo_met = item.get("tipo_metodo_sugerido", "FUERZA").upper() or "FUERZA"
        grupo = item.get("grupo_muscular", "")
        equip = item.get("equipamiento", "")
        musc = item.get("musculos_principales", "")
        ejec = item.get("ejecucion", "")
        err = item.get("errores_frecuentes", "")
        img_raw = item.get("imagen_path", "")

        img_final = img_raw
        if img_raw and os.path.isabs(img_raw) and os.path.isfile(img_raw):
            destino = os.path.join(ASSETS_EJERCICIOS_DIR, os.path.basename(img_raw))
            if os.path.abspath(img_raw) != os.path.abspath(destino):
                shutil.copy2(img_raw, destino)
            img_final = os.path.basename(img_raw)

        cur.execute("SELECT id_ejercicio FROM ejercicios WHERE LOWER(nombre) = LOWER(?)", (nombre,))
        existe = cur.fetchone()
        if existe:
            cur.execute("""
                UPDATE ejercicios
                SET patron_movimiento = ?, tipo_metodo_sugerido = ?, grupo_muscular = ?,
                    equipamiento = ?, musculos_principales = ?, ejecucion = ?,
                    errores_frecuentes = ?,
                    imagen_path = CASE WHEN ? != '' THEN ? ELSE imagen_path END
                WHERE id_ejercicio = ?
            """, (patron, tipo_met, grupo, equip, musc, ejec, err, img_final, img_final, existe["id_ejercicio"]))
            actualizados += 1
        else:
            cur.execute("""
                INSERT INTO ejercicios (
                    nombre, patron_movimiento, tipo_metodo_sugerido, grupo_muscular,
                    equipamiento, musculos_principales, ejecucion, errores_frecuentes, imagen_path
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (nombre, patron, tipo_met, grupo, equip, musc, ejec, err, img_final))
            nuevos += 1

    conn.commit()
    conn.close()
    return nuevos, actualizados
