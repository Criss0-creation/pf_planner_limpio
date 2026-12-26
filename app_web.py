import streamlit as st
import pandas as pd
import os
import database.db_manager as db

st.set_page_config(
    page_title="PF Mensual",
    page_icon="🏋️",
    layout="wide"
)

# 1. Crea/verifica la base de datos automáticamente al abrir la app
db.inicializar_bd()

st.title("🏋️ PF Mensual")
st.caption("Planificador de Entrenamiento — Versión Móvil")

menu = st.sidebar.radio(
    "Navegación",
    ["Biblioteca de Ejercicios", "Importar Excel / CSV", "Exportar Plantilla y PDF"]
)

# --- 1. BIBLIOTECA ---
if menu == "Biblioteca de Ejercicios":
    st.subheader("📚 Mi Biblioteca de Ejercicios")

    try:
        conn = db.get_connection()
        df_ej = pd.read_sql_query("SELECT * FROM ejercicios", conn)
        conn.close()

        if not df_ej.empty:
            busqueda = st.text_input("🔍 Buscar ejercicio", "")
            if busqueda:
                mask = df_ej.apply(lambda col: col.astype(str).str.contains(busqueda, case=False, na=False)).any(axis=1)
                df_ej = df_ej[mask]
            st.dataframe(df_ej, use_container_width=True, hide_index=True)
            st.caption(f"Total mostrados: {len(df_ej)} ejercicios")
        else:
            st.info("Tu base de datos está vacía. Ve a 'Importar Excel / CSV' en el menú para cargar tus ejercicios.")
    except Exception as e:
        st.error(f"Error al leer la tabla 'ejercicios': {e}")
        # Si tu tabla se llama distinto en SQLite, esto te mostrará el nombre real:
        conn = db.get_connection()
        tablas = pd.read_sql_query("SELECT name FROM sqlite_master WHERE type='table';", conn)
        conn.close()
        st.write("Tablas encontradas en tu BD:", tablas["name"].tolist())

# --- 2. IMPORTAR EXCEL / CSV ---
elif menu == "Importar Excel / CSV":
    st.subheader("📥 Importación Masiva")
    archivo = st.file_uploader("Sube tu plantilla_ejercicios.xlsx o .csv", type=["xlsx", "csv"])

    if archivo:
        if archivo.name.endswith(".csv"):
            df_prev = pd.read_csv(archivo)
        else:
            df_prev = pd.read_excel(archivo)

        st.dataframe(df_prev, use_container_width=True, hide_index=True)

        if st.button("Importar a la base de datos"):
            ruta_temp = f"temp_{archivo.name}"
            with open(ruta_temp, "wb") as f:
                f.write(archivo.getbuffer())
            try:
                resultado = db.importar_ejercicios_desde_archivo(ruta_temp)
                st.success(f"Importación completada: {resultado}")
            except Exception as e:
                st.error(f"Error al importar: {e}")
            finally:
                if os.path.exists(ruta_temp):
                    os.remove(ruta_temp)

# --- 3. EXPORTAR PLANTILLA Y PDF ---
elif menu == "Exportar Plantilla y PDF":
    st.subheader("📄 Plantilla Excel y Exportación")

    if st.button("Generar plantilla_ejercicios.xlsx"):
        ruta_plantilla = "plantilla_ejercicios.xlsx"
        try:
            db.exportar_plantilla_excel(ruta_plantilla)
            with open(ruta_plantilla, "rb") as f:
                st.download_button(
                    "⬇️ Descargar plantilla_ejercicios.xlsx",
                    f,
                    file_name="plantilla_ejercicios.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
        except Exception as e:
            st.error(f"Error al generar la plantilla: {e}")

    st.divider()
    st.info("Una vez que veamos que esto abre bien en tu celular, conectamos también core/exportador_pdf.py aquí.")