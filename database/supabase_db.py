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
