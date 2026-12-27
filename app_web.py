
import streamlit as st
import pandas as pd
import os
import database.db_manager as db
import core.exportador_pdf as pdf_exp
import database.supabase_db as sb_db

# 1. Configuración optimizada para móvil
st.set_page_config(
    page_title="PF Mensual",
    page_icon="🏋️",
    layout="centered",
    initial_sidebar_state="collapsed"
)
# Evitar que el traductor automático de Chrome rompa Streamlit
st.markdown('<meta name="google" content="notranslate">', unsafe_allow_html=True)

# 2. Estilos ligeros para apariencia de app móvil
st.markdown("""
    <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2rem;
            padding-left: 1rem;
            padding-right: 1rem;
        }
        .stButton > button, .stDownloadButton > button {
            width: 100%;
            border-radius: 10px;
            font-weight: 600;
            padding: 0.6rem 1rem;
        }
        footer {visibility: hidden;}
        #MainMenu {visibility: hidden;}
    </style>
""", unsafe_allow_html=True)

# 3. Inicializar base de datos y obtener ruta real del archivo .db
db.inicializar_bd()
RUTA_DB = os.path.join(db.obtener_ruta_base(), db.DB_FILENAME)

st.markdown("## 🏋️ PF Mensual")
st.caption("Planificador de Entrenamiento — Versión Móvil")

# 4. Navegación por pestañas superiores
tab_bib, tab_imp, tab_exp, tab_1rm = st.tabs([
    "📚 Biblioteca", "📥 Importar", "📄 Exportar", "🧮 1RM"
])

# ==========================================
# PESTAÑA 1: BIBLIOTECA DE EJERCICIOS
# ==========================================
with tab_bib:
    # --- FORMULARIO MANUAL 1 A 1 CON FOTO ---
    with st.expander("➕ Agregar nuevo ejercicio (1 a 1)", expanded=False):
        with st.form("form_nuevo_ejercicio", clear_on_submit=True):
            nombre = st.text_input("Nombre del ejercicio *", placeholder="Ej: Sentadilla Búlgara")
            col_c1, col_c2 = st.columns(2)
            categoria = col_c1.selectbox(
                "Categoría / Patrón",
                ["Dominante Rodilla", "Dominante Cadera", "Empuje", "Tracción", "Core", "Pliometría", "Movilidad", "Otro"]
            )
            subcategoria = col_c2.text_input("Grupo / Equipamiento", placeholder="Ej: Mancuernas, Barra...")
            descripcion = st.text_area("Indicaciones / Notas técnicas", placeholder="Mantener tronco erguido...")
            foto = st.file_uploader("Foto o referencia (opcional)", type=["png", "jpg", "jpeg"])

            guardar = st.form_submit_button("💾 Guardar ejercicio", type="primary")

            if guardar:
                if not nombre.strip():
                    st.warning("El nombre del ejercicio es obligatorio.")
                else:
                    ruta_img = ""
                    if foto is not None:
                        os.makedirs(db.ASSETS_EJERCICIOS_DIR, exist_ok=True)
                        nombre_archivo = f"{nombre.strip().replace(' ', '_')}_{foto.name}"
                        ruta_img = os.path.join(db.ASSETS_EJERCICIOS_DIR, nombre_archivo)
                        with open(ruta_img, "wb") as f:
                            f.write(foto.getbuffer())

                    try:
                        conn = db.get_connection()
                        cursor = conn.cursor()
                        # Detectar columnas reales de la tabla 'ejercicios'
                        cursor.execute("PRAGMA table_info(ejercicios);")
                        cols_tabla = [fila[1] for fila in cursor.fetchall()]

                        datos_posibles = {
                            "nombre": nombre.strip(),
                            "categoria": categoria,
                            "patron": categoria,
                            "grupo_muscular": subcategoria.strip(),
                            "equipamiento": subcategoria.strip(),
                            "descripcion": descripcion.strip(),
                            "notas": descripcion.strip(),
                            "imagen": ruta_img,
                            "ruta_imagen": ruta_img,
                        }

                        # Filtrar solo las columnas que existen en tu BD
                        cols_insertar = [c for c in datos_posibles if c in cols_tabla]
                        vals_insertar = [datos_posibles[c] for c in cols_insertar]

                        placeholders = ", ".join(["?"] * len(cols_insertar))
                        columnas_sql = ", ".join(cols_insertar)

                        cursor.execute(
                            f"INSERT INTO ejercicios ({columnas_sql}) VALUES ({placeholders})",
                            vals_insertar
                        )
                        conn.commit()
                        conn.close()
                        st.success(f"Ejercicio '{nombre.strip()}' guardado correctamente.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error al guardar el ejercicio: {e}")

    st.divider()

    # --- LISTADO Y BUSCADOR DE EJERCICIOS ---
    try:
        conn = db.get_connection()
        df_ej = pd.read_sql_query("SELECT * FROM ejercicios", conn)
        conn.close()

        if not df_ej.empty:
            col1, col2 = st.columns(2)
            col1.metric("Total Ejercicios", len(df_ej))
            if "categoria" in df_ej.columns:
                col2.metric("Categorías", df_ej["categoria"].nunique())
            else:
                col2.metric("Columnas", len(df_ej.columns))

            busqueda = st.text_input("🔍 Buscar ejercicio", placeholder="Ej: Sentadilla, Empuje...")
            if busqueda:
                mask = df_ej.apply(
                    lambda col: col.astype(str).str.contains(busqueda, case=False, na=False)
                ).any(axis=1)
                df_mostrar = df_ej[mask]
            else:
                df_mostrar = df_ej

            st.caption(f"Mostrando {len(df_mostrar)} de {len(df_ej)} ejercicios")
            st.dataframe(df_mostrar, use_container_width=True, hide_index=True)
        else:
            st.info("Tu biblioteca está vacía. Usa el botón **➕ Agregar nuevo ejercicio** arriba o ve a **📥 Importar**.")
    except Exception as e:
        st.error(f"No se pudo leer la tabla 'ejercicios': {e}")

# ==========================================
# PESTAÑA 2: IMPORTAR EXCEL / CSV
# ==========================================
with tab_imp:
    st.markdown("### Carga masiva de ejercicios")
    st.write("Sube tu archivo `plantilla_ejercicios.xlsx` o `.csv`.")

    archivo = st.file_uploader(
        "Seleccionar archivo",
        type=["xlsx", "csv"],
        label_visibility="collapsed"
    )

    if archivo:
        try:
            if archivo.name.endswith(".csv"):
                df_prev = pd.read_csv(archivo)
            else:
                df_prev = pd.read_excel(archivo)

            st.success(f"Archivo listo: **{archivo.name}** ({len(df_prev)} filas)")
            with st.expander("👁️ Ver vista previa"):
                st.dataframe(df_prev, use_container_width=True, hide_index=True)

            if st.button("🚀 Importar a la base de datos", type="primary"):
                ruta_temp = f"temp_{archivo.name}"
                with open(ruta_temp, "wb") as f:
                    f.write(archivo.getbuffer())
                try:
                    resultado = db.importar_ejercicios_desde_archivo(ruta_temp)
                    st.success(f"¡Importación completada! {resultado}")
                    st.balloons()
                except Exception as e:
                    st.error(f"Error al importar: {e}")
                finally:
                    if os.path.exists(ruta_temp):
                        os.remove(ruta_temp)
        except Exception as e:
            st.error(f"No se pudo leer el archivo: {e}")

# ==========================================
# PESTAÑA 3: EXPORTAR PDF Y PLANTILLA EXCEL
# ==========================================
with tab_exp:
    st.markdown("### Exportar Sesión a PDF")
    try:
        conn = db.get_connection()
        tablas = pd.read_sql_query(
            "SELECT name FROM sqlite_master WHERE type='table';", conn
        )["name"].tolist()

        if "sesiones" in tablas:
            df_ses = pd.read_sql_query("SELECT * FROM sesiones", conn)
            conn.close()

            if not df_ses.empty:
                # Detectar columna de ID (usualmente 'id' o 'id_sesion')
                col_id = "id" if "id" in df_ses.columns else df_ses.columns[0]
                opciones = df_ses[col_id].tolist()

                id_sel = st.selectbox(
                    "Selecciona el ID de la sesión",
                    opciones,
                    format_func=lambda x: f"Sesión #{x}"
                )

                if st.button("📄 Generar PDF de la sesión", type="primary"):
                    ruta_pdf = f"sesion_{id_sel}.pdf"
                    try:
                        pdf_exp.exportar_sesion_pdf(RUTA_DB, int(id_sel), ruta_pdf)
                        with open(ruta_pdf, "rb") as f:
                            st.download_button(
                                label=f"⬇️ Descargar sesion_{id_sel}.pdf",
                                data=f.read(),
                                file_name=f"sesion_{id_sel}.pdf",
                                mime="application/pdf"
                            )
                        st.success("PDF generado correctamente.")
                    except Exception as e:
                        st.error(f"Error al generar el PDF: {e}")
                    finally:
                        if os.path.exists(ruta_pdf):
                            os.remove(ruta_pdf)
            else:
                st.info("Aún no hay sesiones creadas en la base de datos.")
        else:
            conn.close()
            st.warning(f"No se encontró la tabla 'sesiones'. Tablas disponibles: {tablas}")
    except Exception as e:
        st.error(f"Error al consultar las sesiones: {e}")

    st.divider()
    st.markdown("### Plantilla de Excel")
    if st.button("📋 Generar plantilla_ejercicios.xlsx"):
        ruta_plantilla = "plantilla_ejercicios.xlsx"
        try:
            db.exportar_plantilla_excel(ruta_plantilla)
            with open(ruta_plantilla, "rb") as f:
                st.download_button(
                    label="⬇️ Descargar Excel",
                    data=f.read(),
                    file_name="plantilla_ejercicios.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
        except Exception as e:
            st.error(f"Error al generar la plantilla: {e}")

# ==========================================
# PESTAÑA 4: CALCULADORA 1RM (BRZYCKI)
# ==========================================
with tab_1rm:
    st.markdown("### Calculadora rápida de 1RM (Brzycki)")
    col_p, col_r = st.columns(2)
    peso = col_p.number_input("Peso (kg)", min_value=0.0, value=60.0, step=2.5)
    reps = col_r.number_input("Repeticiones (1-15)", min_value=1, max_value=15, value=5, step=1)

    if peso > 0:
        rm_1 = peso if reps == 1 else peso / (1.0278 - 0.0278 * reps)
        st.metric("1RM Estimado", f"{rm_1:.1f} kg")

        porcentajes = [95, 90, 85, 80, 75, 70, 65, 60]
        df_pct = pd.DataFrame({
            "% 1RM": [f"{p}%" for p in porcentajes],
            "Carga (kg)": [f"{rm_1 * (p / 100):.1f} kg" for p in porcentajes]
        })
        st.dataframe(df_pct, use_container_width=True, hide_index=True)
