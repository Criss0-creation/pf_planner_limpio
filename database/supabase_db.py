import streamlit as st
from supabase import create_client, Client
import time

@st.cache_resource
def get_supabase() -> Client:
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)

def obtener_ejercicios():
    sb = get_supabase()
    res = sb.table("ejercicios").select("*").order("id", desc=True).execute()
    return res.data

def subir_foto(archivo_foto, nombre_ejercicio: str) -> str:
    if archivo_foto is None:
        return ""
    sb = get_supabase()
    nombre_limpio = nombre_ejercicio.strip().replace(" ", "_")
    ruta = f"{int(time.time())}_{nombre_limpio}_{archivo_foto.name}"
    datos = archivo_foto.getvalue()
    tipo = archivo_foto.type or "image/jpeg"
    sb.storage.from_("ejercicios").upload(ruta, datos, {"content-type": tipo})
    return sb.storage.from_("ejercicios").get_public_url(ruta)

def agregar_ejercicio(nombre, categoria, grupo_muscular, descripcion, imagen_url=""):
    sb = get_supabase()
    datos = {
        "nombre": nombre.strip(),
        "categoria": categoria,
        "grupo_muscular": grupo_muscular.strip(),
        "descripcion": descripcion.strip(),
        "imagen_url": imagen_url,
    }
    return sb.table("ejercicios").insert(datos).execute()

def importar_lote_ejercicios(df) -> int:
    sb = get_supabase()

    df_clean = df.copy()
    df_clean.columns = [str(c).strip().lower() for c in df_clean.columns]

    mapa_columnas = {
        "nombre": "nombre",
        "ejercicio": "nombre",
        "categoria": "categoria",
        "categoría": "categoria",
        "patron": "categoria",
        "patrón": "categoria",
        "grupo_muscular": "grupo_muscular",
        "grupo": "grupo_muscular",
        "equipamiento": "grupo_muscular",
        "subcategoria": "grupo_muscular",
        "descripcion": "descripcion",
        "descripción": "descripcion",
        "notas": "descripcion",
        "indicaciones": "descripcion",
        "imagen_url": "imagen_url",
        "imagen": "imagen_url",
        "ruta_imagen": "imagen_url",
    }

    registros = []
    for _, fila in df_clean.iterrows():
        item = {
            "nombre": "",
            "categoria": "Otro",
            "grupo_muscular": "",
            "descripcion": "",
            "imagen_url": "",
        }
        for col_excel, col_sb in mapa_columnas.items():
            if col_excel in df_clean.columns:
                valor = fila[col_excel]
                if valor is not None and str(valor).strip().lower() not in ("nan", "none", ""):
                    item[col_sb] = str(valor).strip()

        if item["nombre"]:
            registros.append(item)
# --- PERFILES / ATLETAS ---
def obtener_perfiles():
    sb = get_supabase()
    res = sb.table("perfiles").select("*").order("id", desc=True).execute()
    return res.data

def crear_perfil(nombre, objetivo="", dias_semana=4, notas=""):
    sb = get_supabase()
    return sb.table("perfiles").insert({
        "nombre": nombre.strip(),
        "objetivo": objetivo.strip(),
        "dias_semana": int(dias_semana),
        "notas": notas.strip()
    }).execute()

def eliminar_perfil(perfil_id: int):
    sb = get_supabase()
    return sb.table("perfiles").delete().eq("id", perfil_id).execute()

# --- PLANES MENSUALES ---
def obtener_planes(perfil_id: int):
    sb = get_supabase()
    res = sb.table("planes").select("*").eq("perfil_id", perfil_id).order("id", desc=True).execute()
    return res.data

def crear_plan(perfil_id: int, nombre_plan: str, modelo="Ondulante"):
    sb = get_supabase()
    return sb.table("planes").insert({
        "perfil_id": int(perfil_id),
        "nombre_plan": nombre_plan.strip(),
        "modelo": modelo
    }).execute()
    if not registros:
        return 0

    sb.table("ejercicios").insert(registros).execute()
    return len(registros)
