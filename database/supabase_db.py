import streamlit as st
import pandas as pd
from supabase import create_client, Client
import time
import re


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


def _val(row, col):
    if col in row and pd.notna(row[col]):
        texto = str(row[col]).strip()
        return "" if texto.lower() == "nan" else texto
    return ""


def importar_lote_ejercicios(df: pd.DataFrame) -> int:
    sb = get_supabase()
    # Normaliza espacios y minúsculas en los encabezados
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]

    registros = []
    for _, row in df.iterrows():
        nombre = _val(row, "nombre")
        if not nombre:
            continue

        registros.append({
            "nombre": nombre,
            "categoria": _val(row, "patron_movimiento") or "Otro",
            "patron_movimiento": _val(row, "patron_movimiento"),
            "tipo_metodo_sugerido": _val(row, "tipo_metodo_sugerido"),
            "grupo_muscular": _val(row, "grupo_muscular"),
            "equipamiento": _val(row, "equipamiento"),
            "musculos_principales": _val(row, "musculos_principales"),
            "descripcion": _val(row, "ejecucion"),
            "errores_frecuentes": _val(row, "errores_frecuentes"),
            "imagen_url": _val(row, "imagen_path"),
        })

    if not registros:
        return 0

    sb.table("ejercicios").insert(registros).execute()
    return len(registros)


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


# --- SESIONES SEMANALES DENTRO DE CADA PLAN ---
def obtener_sesiones_plan(plan_id: int):
    sb = get_supabase()
    res = (
        sb.table("sesiones_plan")
        .select("*")
        .eq("plan_id", int(plan_id))
        .order("semana")
        .order("orden")
        .order("id")
        .execute()
    )
    return res.data


def agregar_ejercicio_sesion(plan_id, semana, dia, ejercicio, series, reps, carga="", rpe_rir="", notas=""):
    sb = get_supabase()
    return sb.table("sesiones_plan").insert({
        "plan_id": int(plan_id),
        "semana": int(semana),
        "dia": dia,
        "ejercicio": ejercicio.strip(),
        "series": int(series),
        "reps": str(reps).strip(),
        "carga": str(carga).strip(),
        "rpe_rir": str(rpe_rir).strip(),
        "notas": str(notas).strip()
    }).execute()


def eliminar_ejercicio_sesion(sesion_id: int):
    sb = get_supabase()
    return sb.table("sesiones_plan").delete().eq("id", int(sesion_id)).execute()


# --- REGISTRO HISTÓRICO DE 1RM POR ATLETA ---
def obtener_registros_1rm(perfil_id: int):
    sb = get_supabase()
    res = (
        sb.table("registros_1rm")
        .select("*")
        .eq("perfil_id", int(perfil_id))
        .order("fecha", desc=True)
        .order("id", desc=True)
        .execute()
    )
    return res.data


def guardar_registro_1rm(perfil_id, ejercicio, peso, reps, rm_estimado):
    sb = get_supabase()
    return sb.table("registros_1rm").insert({
        "perfil_id": int(perfil_id),
        "ejercicio": ejercicio.strip(),
        "peso": float(peso),
        "reps": int(reps),
        "rm_estimado": round(float(rm_estimado), 1)
    }).execute()


def subir_imagen_ejercicio(archivo_bytes: bytes, nombre_archivo: str, bucket: str = "ejercicios") -> str:
    """Sube una imagen a Supabase Storage y devuelve su URL pública."""
    sb = get_supabase()
    # Limpia el nombre para evitar caracteres raros o colisiones
    ext = nombre_archivo.split(".")[-1].lower() if "." in nombre_archivo else "jpg"
    nombre_limpio = re.sub(r"[^a-zA-Z0-9_-]", "_", nombre_archivo.rsplit(".", 1)[0])
    ruta = f"ej_{nombre_limpio}_{int(time.time())}.{ext}"

    content_type = "image/png" if ext == "png" else "image/jpeg"
    sb.storage.from_(bucket).upload(
        path=ruta,
        file=archivo_bytes,
        file_options={"content-type": content_type}
    )
    return sb.storage.from_(bucket).get_public_url(ruta)


def actualizar_ejercicio(ej_id: int, datos: dict):
    """Actualiza los campos indicados de un ejercicio existente en Supabase."""
    sb = get_supabase()
    return sb.table("ejercicios").update(datos).eq("id", int(ej_id)).execute()


def obtener_todas_las_sesiones_plan():
    sb = get_supabase()
    res = (
        sb.table("sesiones_plan")
        .select("*")
        .order("plan_id")
        .order("semana")
        .order("id")
        .execute()
    )
    return res.data or []


def marcar_estado_sesion_dia(plan_id: int, semana: int, dia: str, estado: str):
    sb = get_supabase()
    completada_at = "now()" if estado == "terminada" else None
    return (
        sb.table("sesiones_plan")
        .update({"estado": estado, "completada_at": completada_at})
        .eq("plan_id", int(plan_id))
        .eq("semana", int(semana))
        .eq("dia", dia)
        .execute()
    )

def actualizar_ejercicio_sesion(sesion_id: int, series, reps, carga="", rpe_rir="", notas="", dia=None):
    sb = get_supabase()
    datos = {
        "series": int(series),
        "reps": str(reps).strip(),
        "carga": str(carga).strip(),
        "rpe_rir": str(rpe_rir).strip(),
        "notas": str(notas).strip(),
    }
    if dia is not None:
        datos["dia"] = str(dia).strip()
    return sb.table("sesiones_plan").update(datos).eq("id", int(sesion_id)).execute()


def intercambiar_orden_sesiones(id_a: int, orden_a: int, id_b: int, orden_b: int):
    """Intercambia la posición de dos ejercicios dentro del mismo día."""
    sb = get_supabase()
    sb.table("sesiones_plan").update({"orden": int(orden_b)}).eq("id", int(id_a)).execute()
    sb.table("sesiones_plan").update({"orden": int(orden_a)}).eq("id", int(id_b)).execute()
