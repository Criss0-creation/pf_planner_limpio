import streamlit as st
import pandas as pd
import os
import database.db_manager as db

# 1. Configuración optimizada para móvil (barra lateral colapsada por defecto)
st.set_page_config(
    page_title="PF Mensual",
    page_icon="🏋️",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# 2. Estilos ligeros para apariencia de app móvil más limpia
st.markdown("""
    <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2rem;
            padding-left: 1rem;
            padding-right: 1rem;
        }
        /* Botones más cómodos para tocar en pantalla táctil */
        .stButton > button, .stDownloadButton > button {
            width: 100%;
            border-radius: 10px;
            font-weight: 600;
            padding: 0.6rem 1rem;
        }
        /* Oculta el pie de página de Streamlit */
        footer {visibility: hidden;}
        #MainMenu {visibility: hidden;}
    </style>
""", unsafe_allow_html=True)

# 3. Inicializar base de datos
db.inicializar_bd()

# Encabezado compacto
st.markdown("## 🏋️ PF Mensual")
st.caption("Planificador de Entrenamiento — Versión Móvil")

# 4. Navegación por pestañas superiores (ideal para móvil)
tab_bib, tab_imp, tab_exp = st.tabs(["📚 Biblioteca", "📥 Importar", "📄 Exportar"])

# ==========================================
# PESTAÑA 1: BIBLIOTECA DE EJERCICIOS
# ==========================================
with tab_bib:
    try:
        conn = db.get_connection()
        df_ej = pd.read_sql_query("SELECT * FROM ejercicios", conn)
        conn.close()

        if not df_ej.empty:
            # Métrica rápida
            col1, col2 = st.columns(2)
            col1.metric("Total Ejercicios", len(df_ej))
            if "categoria" in df_ej.columns:
                col2.metric("Categorías", df_ej["categoria"].nunique())
            else:
                col2.metric("Columnas", len(df_ej.columns))

            busqueda = st.text_input("🔍 Buscar por nombre o categoría", placeholder="Ej: Sentadilla, Empuje...")
            if busqueda:
                mask = df_ej.apply(
                    lambda col: col.astype(str).str.contains(busqueda, case=False, na=False)
                ).any(axis=1)
                df_mostrar = df_ej[mask]
            else:
                df_mostrar = df_ej

            st.caption(f"Mostrando {len(df_mostrar)} de {len(df_ej)} ejercicios")

            # Vista en tabla compacta adaptable a celular
            st.dataframe(df_mostrar, use_container_width=True, hide_index=True)

        else:
            st.info("Tu biblioteca está vacía. Ve a la pestaña **📥 Importar** para cargar tu Excel o CSV de ejercicios.")

    except Exception as e:
        st.error(f"No se pudo leer la tabla 'ejercicios': {e}")
        conn = db.get_connection()
        tablas = pd.read_sql_query("SELECT name FROM sqlite_master WHERE type='table';", conn)
        conn.close()
        st.write("Tablas encontradas en tu BD:", tablas["name"].tolist())

# ==========================================
# PESTAÑA 2: IMPORTAR EXCEL / CSV
# ==========================================
with tab_imp:
    st.markdown("### Carga masiva de ejercicios")
    st.write("Sube tu archivo `plantilla_ejercicios.xlsx` o `.csv` desde tu teléfono o computador.")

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

            st.success(f"Archivo listo: **{archivo.name}** ({len(df_prev)} filas detectadas)")

            with st.expander("👁️ Ver vista previa de los datos"):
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
# PESTAÑA 3: EXPORTAR PLANTILLA Y PDF
# ==========================================
with tab_exp:
    st.markdown("### Plantilla de Excel")
    st.write("Descarga la plantilla base con el formato exacto para rellenar tus ejercicios.")

    if st.button("📋 Generar plantilla_ejercicios.xlsx"):
        ruta_plantilla = "plantilla_ejercicios.xlsx"
        try:
            db.exportar_plantilla_excel(ruta_plantilla)
            with open(ruta_plantilla, "rb") as f:
                st.download_button(
                    label="⬇️ Descargar Excel",
                    data=f,
                    file_name="plantilla_ejercicios.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    type="primary"
                )
        except Exception as e:
            st.error(f"Error al generar la plantilla: {e}")

    st.divider()
    st.markdown("### Exportar Sesión a PDF")
    st.info("Próximo paso: conectar aquí `core/exportador_pdf.py` para descargar las sesiones en PDF directo al celular.")
