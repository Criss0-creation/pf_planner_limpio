
import streamlit as st
import pandas as pd
import os
import database.db_manager as db
import core.exportador_pdf as pdf_exp
import core.exportador_excel as xlsx_exp
import database.supabase_db as sb_db
import io
import re

from pathlib import Path
from ui.estilos import aplicar_estilos, render_hero, render_kpis

# 1. Configuración optimizada para móvil
logo_path = Path("assets/logo_equipo.png")
st.set_page_config(
    page_title="Planificador · Mensual",
    page_icon=str(logo_path) if logo_path.exists() else "🏋️",
    layout="wide",
)


aplicar_estilos()
NOMBRE_EQUIPO_DEFAULT = "C&C · Ciencia y Entrenamiento"

if "nombre_equipo_pf" not in st.session_state:
    st.session_state["nombre_equipo_pf"] = NOMBRE_EQUIPO_DEFAULT

nombre_equipo = st.session_state["nombre_equipo_pf"]

render_hero(
    "Planificador · Mensual",
    "Ciencia y Entrenamiento",
    equipo=" C & C ",
    ruta_logo=logo_path,
)

perfiles_kpi = sb_db.obtener_perfiles() or []
ejercicios_kpi = sb_db.obtener_ejercicios() or []
planes_kpi = []
for p in perfiles_kpi:
    planes_kpi.extend(sb_db.obtener_planes(p["id"]) or [])

ultimo_1rm_txt = "—"
for p in perfiles_kpi:
    regs = sb_db.obtener_registros_1rm(p["id"]) or []
    if regs:
        ultimo_1rm_txt = f"{regs[0]['rm_estimado']} kg"
        break

render_kpis(len(perfiles_kpi), len(planes_kpi), len(ejercicios_kpi), ultimo_1rm_txt)

with st.sidebar:
    if logo_path.exists():
        st.image(str(logo_path), use_container_width=True)
    st.markdown("### Organizacion de Atletas")
    nuevo_equipo = st.text_input(
        "Equipo",
        value=st.session_state["nombre_equipo_pf"],
        key="input_equipo_sidebar",
    ).strip()

    if nuevo_equipo and nuevo_equipo != st.session_state["nombre_equipo_pf"]:
        st.session_state["nombre_equipo_pf"] = nuevo_equipo
        st.rerun()

    st.caption(f"Plantel activo: {len(perfiles_kpi)} atletas")

    with st.expander("Perfiles / Notas", expanded=False):
        if perfiles_kpi:
            for p in perfiles_kpi:
                nombre_atleta = (p.get("nombre") or "Sin nombre").strip()
                objetivo = (p.get("objetivo") or "").strip()
                dias = p.get("dias_semana")
                notas = (p.get("notas") or "").strip()

                meta_extra = []
                if objetivo:
                    meta_extra.append(objetivo)
                if dias:
                    meta_extra.append(f"{dias} días/sem")

                st.markdown(f"**{nombre_atleta}**")
                if meta_extra:
                    st.caption(" · ".join(meta_extra))
                st.markdown(f"Nota: {notas if notas else 'Sin observaciones.'}")
                st.markdown("---")
        else:
            st.caption("No hay atletas activos registrados.")
            
# 2. Evitar que el traductor automático de Chrome rompa Streamlit
st.markdown('<meta name="google" content="notranslate">', unsafe_allow_html=True)

# 3. Inicializar base de datos y obtener ruta real del archivo .db
db.inicializar_bd()
RUTA_DB = os.path.join(db.obtener_ruta_base(), db.DB_FILENAME)

# 4. Navegación por pestañas superiores
tab_perfiles, tab_bib, tab_imp, tab_exp, tab_1rm = st.tabs([
    "👥 Perfiles", "📚 Biblioteca", "📥 Importar", "📄 Exportar", "🧮 1RM"
])

# ==========================================
# PESTAÑA 0: PERFILES Y PLANES MENSUALES
# ==========================================
with tab_perfiles:
    st.markdown("### Atletas / Perfiles")

    # Formulario desplegable para crear un nuevo atleta
    with st.expander("➕ Nuevo Perfil / Atleta", expanded=False):
        with st.form("form_nuevo_perfil", clear_on_submit=True):
            p_nombre = st.text_input("Nombre del atleta *", placeholder="Ej: Juan Pérez")
            col_p1, col_p2 = st.columns(2)
            p_objetivo = col_p1.text_input("Objetivo", placeholder="Ej: Fuerza, Hipertrofia...")
            p_dias = col_p2.number_input("Días por semana", min_value=1, max_value=7, value=4, step=1)
            p_notas = st.text_area("Notas / Lesiones", placeholder="Observaciones...")
            btn_crear_perfil = st.form_submit_button("💾 Guardar Perfil", type="primary")

            if btn_crear_perfil:
                if not p_nombre.strip():
                    st.warning("El nombre del atleta es obligatorio.")
                else:
                    try:
                        sb_db.crear_perfil(p_nombre, p_objetivo, p_dias, p_notas)
                        st.success(f"Perfil '{p_nombre.strip()}' creado.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error al crear perfil: {e}")

    st.divider()

    # Selector de perfil y gestión de sus planes mensuales
    try:
        perfiles = sb_db.obtener_perfiles()

        if not perfiles:
            st.info("Aún no tienes perfiles creados. Usa **➕ Nuevo Perfil / Atleta** arriba para empezar.")
        else:
            mapa_perfiles = {p["id"]: p for p in perfiles}
            id_perfil_sel = st.selectbox(
                "Selecciona un atleta",
                options=list(mapa_perfiles.keys()),
                format_func=lambda pid: f"{mapa_perfiles[pid]['nombre']} ({mapa_perfiles[pid].get('dias_semana', 4)} días/sem)"
            )
            perfil_actual = mapa_perfiles[id_perfil_sel]

            # Resumen rápido del atleta
            col_info1, col_info2 = st.columns([3, 1])
            with col_info1:
                st.caption(f"**Objetivo:** {perfil_actual.get('objetivo') or 'Sin definir'}")
                if perfil_actual.get("notas"):
                    st.caption(f"**Notas:** {perfil_actual['notas']}")
            with col_info2:
                if st.button("🗑️ Borrar", key=f"del_p_{id_perfil_sel}"):
                    sb_db.eliminar_perfil(id_perfil_sel)
                    st.warning("Perfil eliminado.")
                    st.rerun()

            st.markdown("#### Planes Mensuales (4 Semanas)")

            # Crear nuevo plan para el atleta seleccionado
            with st.expander("➕ Nuevo Plan para este atleta", expanded=False):
                with st.form("form_nuevo_plan", clear_on_submit=True):
                    nombre_plan = st.text_input("Nombre del plan *", placeholder="Ej: Mesociclo 1 - Pretemporada")
                    modelo_plan = st.selectbox("Modelo de periodización", ["Ondulante", "ATR", "Pendular", "Lineal"])
                    btn_crear_plan = st.form_submit_button("📅 Crear Plan", type="primary")

                    if btn_crear_plan:
                        if not nombre_plan.strip():
                            st.warning("El nombre del plan es obligatorio.")
                        else:
                            try:
                                sb_db.crear_plan(id_perfil_sel, nombre_plan, modelo_plan)
                                st.success(f"Plan '{nombre_plan.strip()}' creado.")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Error al crear plan: {e}")

            # Listar planes existentes del atleta
            planes = sb_db.obtener_planes(id_perfil_sel)
            if planes:
                df_planes = pd.DataFrame(planes)[["nombre_plan", "modelo", "fecha_inicio"]]
                df_planes.columns = ["Plan", "Modelo", "Inicio"]
                st.dataframe(df_planes, use_container_width=True, hide_index=True)
                # --- GESTIÓN DE SESIONES SEMANALES DEL PLAN ---
                st.divider()
                st.markdown("#### 🗓️ Sesiones del Plan")
                mapa_planes = {pl["id"]: pl for pl in planes}
                id_plan_sel = st.selectbox(
                    "Selecciona un plan para ver o editar sus sesiones",
                    options=list(mapa_planes.keys()),
                    format_func=lambda plid: f"{mapa_planes[plid]['nombre_plan']} ({mapa_planes[plid].get('modelo', '')})"
                )

                # Cargar nombres de ejercicios desde la Biblioteca para autocompletar
                lista_ej_nombres = []
                try:
                    ej_cloud = sb_db.obtener_ejercicios()
                    lista_ej_nombres = sorted({e["nombre"] for e in ej_cloud if e.get("nombre")})
                except Exception:
                    pass
                       # Cargar ejercicios desde la Biblioteca para filtrar y autocompletar
                ej_cloud = []
                try:
                    ej_cloud = sb_db.obtener_ejercicios() or []
                except Exception:
                    ej_cloud = []

                with st.expander("➕ Agregar ejercicio a una sesión", expanded=False):
                    # Filtros fuera del form para que actualicen la lista al instante
                    col_f1, col_f2, col_f3 = st.columns(3)
                    metodos = sorted({
                        (e.get("metodos") or e.get("tipo_metodo_sugerido") or "").strip()
                        for e in ej_cloud
                        if (e.get("metodos") or e.get("tipo_metodo_sugerido") or "").strip()
                    })   
                    categorias = sorted({
                        (e.get("categoria") or e.get("patron_movimiento") or "").strip()
                        for e in ej_cloud
                        if (e.get("categoria") or e.get("patron_movimiento") or "").strip()
                    })
                    grupos = sorted({
                        (e.get("grupo_muscular") or "").strip()
                        for e in ej_cloud
                        if (e.get("grupo_muscular") or "").strip()
                    })

                    f_cat = col_f1.selectbox("Categoría / Patrón", ["Todos"] + categorias, key="filtro_ses_cat")
                    f_grp = col_f2.selectbox("Grupo muscular", ["Todos"] + grupos, key="filtro_ses_grp")
                    f_met = col_f3.selectbox("Metodología", ["Todos"] + metodos , key="filtro_ses_met")

                    ej_filtrados = ej_cloud
                    if f_cat != "Todos":
                        ej_filtrados = [
                            e for e in ej_filtrados
                            if (e.get("categoria") or e.get("patron_movimiento") or "").strip() == f_cat
                        ]
                    if f_grp != "Todos":
                        ej_filtrados = [
                            e for e in ej_filtrados
                            if (e.get("grupo_muscular") or "").strip() == f_grp
                        ]
                    if f_met != "Todos":
                        ej_filtrados = [
                            e for e in ej_filtrados
                            if f_met in (e.get("tipo_metodo_sugerido") or "").strip() == f_met
                        ]

                    nombres_filtrados = sorted({e["nombre"] for e in ej_filtrados if e.get("nombre")})

                    with st.form(f"form_add_sesion_{id_perfil_sel}_{id_plan_sel}", clear_on_submit=True):
                        col_s1, col_s2 = st.columns(2)
                        s_sem = col_s1.selectbox("Semana", [1, 2, 3, 4])
                        s_dia = col_s2.selectbox("Día", ["Día 1", "Día 2", "Día 3", "Día 4", "Día 5", "Día 6"])

                        if nombres_filtrados:
                            s_ej = st.selectbox(
                                f"Ejercicio ({len(nombres_filtrados)} coincidencia/s)",
                                nombres_filtrados
                            )
                        else:
                            s_ej = st.text_input("Ejercicio (manual)", placeholder="Ej: Sentadilla Trasera")

                        col_s3, col_s4, col_s5 = st.columns(3)
                        s_series = col_s3.number_input("Series", min_value=1, max_value=20, value=3)
                        s_reps = col_s4.text_input("Reps", value="8")
                        s_carga = col_s5.text_input("Carga / %", placeholder="Ej: 60 kg / 75%")

                        col_s6, col_s7 = st.columns(2)
                        s_rpe = col_s6.text_input("RPE / RIR", placeholder="Ej: RPE 8")
                        s_notas = col_s7.text_input("Notas", placeholder="Pausa 2s...")

                        if st.form_submit_button("💾 Añadir a la sesión", type="primary"):
                            if not s_ej.strip():
                                st.warning("Debes indicar un ejercicio.")
                            else:
                                sb_db.agregar_ejercicio_sesion(
                                    id_plan_sel, s_sem, s_dia, s_ej, s_series, s_reps, s_carga, s_rpe, s_notas
                                )
                                st.success("Ejercicio agregado al plan.")
                                st.rerun()

                # Mostrar ejercicios del plan filtrados por semana con borrado individual
                sesiones = sb_db.obtener_sesiones_plan(id_plan_sel) or []
                if sesiones:
                    modelo_actual = mapa_planes[id_plan_sel].get("modelo") or "General"
                    st.markdown(f'<span class="pf-badge">{modelo_actual}</span>', unsafe_allow_html=True)

                    sem_ver = st.radio("Ver semana:", [1, 2, 3, 4], horizontal=True, key=f"ver_sem_plan_{id_plan_sel}")
                    ses_sem = [s for s in sesiones if int(s.get("semana", 1)) == sem_ver]

                if ses_sem:
                    dias = sorted({(s.get("dia") or "Sin día").strip() for s in ses_sem})
                    for dia in dias:
                        ses_dia = sorted(
                            [x for x in ses_sem if (x.get("dia") or "Sin día").strip() == dia],
                            key=lambda x: (int(x.get("orden") or 0), int(x["id"])),
                        )
                        estado_actual = (ses_dia[0].get("estado") or "pendiente").strip().lower() if ses_dia else "pendiente"
                        es_lista = estado_actual == "terminada"

                        col_d1, col_d2 = st.columns([6, 2])
                        with col_d1:
                            badge_txt = "✅ Terminada" if es_lista else "⏳ Pendiente"
                            st.markdown(f'<div class="pf-day-title">{dia} · {badge_txt}</div>', unsafe_allow_html=True)
                        with col_d2:
                            etiqueta_btn = "Marcar pendiente" if es_lista else "Marcar lista"
                            if st.button(etiqueta_btn, key=f"toggle_dia_{id_plan_sel}_{sem_ver}_{dia}"):
                                nuevo_estado = "pendiente" if es_lista else "terminada"
                                sb_db.marcar_estado_sesion_dia(id_plan_sel, sem_ver, dia, nuevo_estado)
                                st.rerun()

                        # Este bucle va AL NIVEL de col_d1/col_d2, NO dentro de `with col_d2:`
                        for idx, s in enumerate(ses_dia):
                            sid = s["id"]
                            detalle = f"{s.get('series', '')}x{s.get('reps', '')}"
                            if s.get("carga"):
                                detalle += f" · {s['carga']}"
                            if s.get("rpe_rir"):
                                detalle += f" · {s['rpe_rir']}"
                            if s.get("notas"):
                                detalle += f" · {s['notas']}"

                            col_card, col_ord, col_edit, col_del = st.columns([6.5, 1.3, 1.0, 1.2])
                            with col_card:
                                st.markdown(
                                    f"""
                                    <div class="pf-session-card">
                                        <div><strong>{idx + 1}. {s.get('ejercicio', '')}</strong></div>
                                        <div class="pf-session-meta">{detalle}</div>
                                    </div>
                                    """,
                                    unsafe_allow_html=True,
                                )

                            with col_ord:
                                b_up, b_dn = st.columns(2)
                                with b_up:
                                    if st.button("⬆️", key=f"up_{sid}", disabled=(idx == 0), help="Subir orden"):
                                        prev = ses_dia[idx - 1]
                                        ord_a = int(s.get("orden") or idx + 1)
                                        ord_b = int(prev.get("orden") or idx)
                                        if ord_a == ord_b:
                                            ord_a, ord_b = idx + 1, idx
                                        sb_db.intercambiar_orden_sesiones(sid, ord_a, prev["id"], ord_b)
                                        st.rerun()
                                with b_dn:
                                    if st.button("⬇️", key=f"dn_{sid}", disabled=(idx == len(ses_dia) - 1), help="Bajar orden"):
                                        nxt = ses_dia[idx + 1]
                                        ord_a = int(s.get("orden") or idx + 1)
                                        ord_b = int(nxt.get("orden") or idx + 2)
                                        if ord_a == ord_b:
                                            ord_a, ord_b = idx + 1, idx + 2
                                        sb_db.intercambiar_orden_sesiones(sid, ord_a, nxt["id"], ord_b)
                                        st.rerun()

                            with col_edit:
                                edit_key = f"edit_ses_{sid}"
                                if st.button("✏️", key=f"btn_edit_{sid}", help="Editar ejercicio"):
                                    st.session_state[edit_key] = not st.session_state.get(edit_key, False)
                                    st.rerun()

                            with col_del:
                                confirm_key = f"confirm_del_ses_{sid}"
                                if st.session_state.get(confirm_key):
                                    if st.button("Confirmar", key=f"ok_del_{sid}", type="secondary"):
                                        sb_db.eliminar_ejercicio_sesion(sid)
                                        st.session_state.pop(confirm_key, None)
                                        st.rerun()
                                    if st.button("Cancelar", key=f"no_del_{sid}", type="secondary"):
                                        st.session_state.pop(confirm_key, None)
                                        st.rerun()
                else:
                    if st.button("Borrar", key=f"ask_del_{sid}", type="secondary", help="Eliminar ejercicio"):
                        st.session_state[confirm_key] = True
                        st.rerun()

                # Formulario desplegable de edición inline
                if st.session_state.get(f"edit_ses_{sid}"):
                    with st.form(key=f"form_edit_{sid}"):
                        ec1, ec2, ec3, ec4 = st.columns([1, 1.2, 1.4, 1.2])
                        with ec1:
                            n_series = st.number_input("Series", min_value=1, value=int(s.get("series") or 1))
                        with ec2:
                            n_reps = st.text_input("Reps", value=str(s.get("reps") or ""))
                        with ec3:
                            n_carga = st.text_input("Carga", value=str(s.get("carga") or ""))
                        with ec4:
                            n_rpe = st.text_input("RPE/RIR", value=str(s.get("rpe_rir") or ""))
                        n_notas = st.text_input("Pausa / Notas", value=str(s.get("notas") or ""))

                        fc1, fc2 = st.columns([1, 1])
                        guardar = fc1.form_submit_button("💾 Guardar cambios", type="primary")
                        cancelar = fc2.form_submit_button("Cancelar")

                        if guardar:
                            sb_db.actualizar_ejercicio_sesion(
                                sid, n_series, n_reps, n_carga, n_rpe, n_notas
                            )
                            st.session_state.pop(f"edit_ses_{sid}", None)
                            st.rerun()
                        if cancelar:
                            st.session_state.pop(f"edit_ses_{sid}", None)
                            st.rerun()
                else:
                    st.info(f"Sin ejercicios en la Semana {sem_ver}.")
    except Exception as e:
        st.error(f"Error al cargar perfiles desde Supabase: {e}")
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
                    try:
                        url_foto = sb_db.subir_foto(foto, nombre) if foto is not None else ""
                        sb_db.agregar_ejercicio(nombre, categoria, subcategoria, descripcion, url_foto)
                        st.success(f"Ejercicio '{nombre.strip()}' guardado en la nube.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error al guardar en Supabase: {e}")
    st.divider()

    # --- LISTADO Y BUSCADOR DE EJERCICIOS ---
    try:
        ejercicios = sb_db.obtener_ejercicios()
        datos_ej = sb_db.obtener_ejercicios()
        df_ej = pd.DataFrame(datos_ej)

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
                
            ids_filtrados = set(df_mostrar["id"].tolist()) if "id" in df_mostrar.columns else set()
            ejercicios_mostrar = (
                [e for e in ejercicios if e.get("id") in ids_filtrados]
                if ids_filtrados
                else df_mostrar.to_dict("records")
            )
            
            st.caption(f"Mostrando {len(df_mostrar)} de {len(df_ej)} ejercicios")

            vista = st.radio("Vista", ["Tarjetas", "Tabla"], horizontal=True, key="vista_bib")

            if vista == "Tabla":
                cols_tbl = ["nombre", "grupo_muscular", "equipamiento", "tipo_metodo_sugerido"]
                cols_exist = [c for c in cols_tbl if c in df_mostrar.columns]
                st.dataframe(df_mostrar[cols_exist], use_container_width=True, hide_index=True)
            else:
                n_cols = 3
                for i in range(0, len(ejercicios_mostrar), n_cols):
                    fila = ejercicios_mostrar[i:i + n_cols]
                    cols = st.columns(n_cols)
                    for col, ej in zip(cols, fila):
                        with col:
                            st.markdown('<div class="pf-bib-card">', unsafe_allow_html=True)
                            img_url = (ej.get("imagen_url") or "").strip()
                            if img_url.startswith("http"):
                                st.image(img_url, use_container_width=True)
                            else:
                                st.markdown('<div class="pf-img-placeholder">Sin imagen</div>', unsafe_allow_html=True)

                            st.markdown(f"**{ej.get('nombre', '')}**")
                            meta = " · ".join([v for v in [ej.get("grupo_muscular"), ej.get("equipamiento")] if v])
                            if meta:
                                st.caption(meta)
                            if ej.get("tipo_metodo_sugerido"):
                                st.markdown(f'<span class="pf-badge">{ej["tipo_metodo_sugerido"]}</span>', unsafe_allow_html=True)
                            st.markdown('</div>', unsafe_allow_html=True)
                            
            st.dataframe(df_mostrar, use_container_width=True, hide_index=True)
        st.divider()
        
        with st.expander("✏️ Editar ejercicio / Agregar o cambiar imagen", expanded=False):
            mapa_ej = {e["id"]: e for e in ejercicios}
            id_ej_sel = st.selectbox(
                "Selecciona el ejercicio a editar",
                options=list(mapa_ej.keys()),
                format_func=lambda eid: f"{mapa_ej[eid]['nombre']} — {mapa_ej[eid].get('grupo_muscular', '')}"
            )
            ej_act = mapa_ej[id_ej_sel]

        # Vista previa de la imagen actual si existe
            img_actual = ej_act.get("imagen_url") or ""
            if img_actual.startswith("http"):
                st.image(img_actual, caption="Imagen actual", width=260)
            else:
                st.caption("Sin imagen cargada en la nube.")

            with st.form(f"form_edit_ej_{id_ej_sel}"):
                col_e1, col_e2 = st.columns(2)
                e_nombre = col_e1.text_input("Nombre", value=ej_act.get("nombre") or "")
                e_grupo = col_e2.text_input("Grupo muscular", value=ej_act.get("grupo_muscular") or "")

                col_e3, col_e4 = st.columns(2)
                e_equip = col_e3.text_input("Equipamiento", value=ej_act.get("equipamiento") or "")
                e_patron = col_e4.text_input("Patrón de movimiento", value=ej_act.get("patron_movimiento") or "")

                e_desc = st.text_area("Ejecución / Descripción", value=ej_act.get("descripcion") or "")
                e_errores = st.text_area("Errores frecuentes", value=ej_act.get("errores_frecuentes") or "")

                # Subida de nueva imagen
                nueva_img = st.file_uploader(
                    "Subir nueva imagen (opcional, JPG/PNG)",
                    type=["jpg", "jpeg", "png"],
                    key=f"up_img_{id_ej_sel}"
                )

                if st.form_submit_button("💾 Guardar cambios", type="primary"):
                    try:
                        datos_update = {
                            "nombre": e_nombre.strip(),
                            "grupo_muscular": e_grupo.strip(),
                            "equipamiento": e_equip.strip(),
                            "patron_movimiento": e_patron.strip(),
                            "descripcion": e_desc.strip(),
                            "errores_frecuentes": e_errores.strip(),
                        }
                        if nueva_img is not None:
                            url_publica = sb_db.subir_imagen_ejercicio(nueva_img.getvalue(), nueva_img.name)
                            datos_update["imagen_url"] = url_publica

                        sb_db.actualizar_ejercicio(id_ej_sel, datos_update)
                        st.success(f"Ejercicio '{e_nombre.strip()}' actualizado.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error al actualizar el ejercicio: {e}")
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

            if st.button("🚀 Importar en bloque a Supabase", type="primary"):
                try:
                    cantidad = sb_db.importar_lote_ejercicios(df_prev)
                    if cantidad and cantidad > 0:
                        st.success(f"¡Importación completada! Se subieron {cantidad} ejercicios a la nube.")
                        st.cache_data.clear()  # Por si tienes caché activo
                        st.rerun()
                        st.balloons()
                    else:
                        st.warning("No se encontraron filas con una columna de 'nombre' válida para importar.")
                except Exception as e:
                    st.error(f"Error al importar a Supabase: {e}")
        except Exception as e:
            st.error(f"No se pudo leer el archivo: {e}")

# ==========================================
# PESTAÑA 3: EXPORTAR PDF Y PLANTILLA EXCEL
# ==========================================
with tab_exp:
    st.markdown("### Exportar Sesión a PDF")
    perfiles_exp = sb_db.obtener_perfiles() or []
    if not perfiles_exp:
        st.info("Aún no hay perfiles creados.")
    else:
        mapa_p = {p["id"]: p for p in perfiles_exp}
        id_p = st.selectbox(
            "Atleta",
            list(mapa_p.keys()),
            format_func=lambda pid: mapa_p[pid]["nombre"],
            key="exp_perfil",
        )
        planes_exp = sb_db.obtener_planes(id_p) or []
        if not planes_exp:
            st.info("Este atleta no tiene planes creados.")
        else:
            mapa_pl = {pl["id"]: pl for pl in planes_exp}
            id_pl = st.selectbox(
                "Plan",
                list(mapa_pl.keys()),
                format_func=lambda plid: f"{mapa_pl[plid]['nombre_plan']} ({mapa_pl[plid].get('modelo', '')})",
                key="exp_plan",
            )
            ses_exp = sb_db.obtener_sesiones_plan(id_pl) or []
            if not ses_exp:
                st.info("Aún no hay sesiones cargadas en este plan.")
            else:
                semanas_disp = sorted({int(s.get("semana", 1)) for s in ses_exp})
                sem_exp = st.selectbox("Semana", semanas_disp, key="exp_sem")
                dias_disp = sorted({
                    (s.get("dia") or "Día 1").strip()
                    for s in ses_exp
                    if int(s.get("semana", 1)) == sem_exp
                })
                dia_exp = st.selectbox("Sesión / Día", ["Todas"] + dias_disp, key="exp_dia")

                filas_pdf = [
                    s for s in ses_exp
                    if int(s.get("semana", 1)) == sem_exp
                    and (dia_exp == "Todas" or (s.get("dia") or "").strip() == dia_exp)
                ]

                df_exp = pd.DataFrame(filas_pdf)
                for col_def, val_def in [("estado", "pendiente"), ("notas", ""), ("rpe_rir", ""), ("carga", "")]:
                    if col_def not in df_exp.columns:
                        df_exp[col_def] = val_def
                cols_exp = [c for c in ["dia", "ejercicio", "series", "reps", "carga", "rpe_rir", "estado", "notas"] if c in df_exp.columns]
                st.dataframe(df_exp[cols_exp], use_container_width=True, hide_index=True)

                firma_equipo = (st.session_state.get("nombre_equipo_pf") or "C&C · Ciencia y Entrenamiento").strip()
                atleta_nombre = mapa_p[id_p]["nombre"]
                plan_info = mapa_pl[id_pl]
                slug_dia = re.sub(r"[^a-zA-Z0-9_-]+", "_", dia_exp.lower()).strip("_") or "todas"
                nombre_archivo = f"plan_{id_pl}_sem{sem_exp}_{slug_dia}.pdf"

                pdf_state_key = f"pdf_bytes_{id_pl}_{sem_exp}_{slug_dia}"
                pdf_name_key = f"pdf_name_{id_pl}_{sem_exp}_{slug_dia}"

                if st.button("📄 Generar PDF de la sesión", type="primary", key="btn_gen_pdf_sb"):
                    try:
                        buf = io.BytesIO()
                        pdf_exp.exportar_sesion_supabase_pdf(
                            salida_pdf=buf,
                            atleta=mapa_p[id_p],
                            plan=plan_info,
                            semana=sem_exp,
                            dia=dia_exp,
                            filas=filas_pdf,
                            firma_equipo=firma_equipo,
                            logo_path=logo_path,
                        )
                        st.session_state[pdf_state_key] = buf.getvalue()
                        st.session_state[pdf_name_key] = nombre_archivo
                        st.success("PDF generado correctamente.")
                    except Exception as e:
                        st.error(f"Error al generar el PDF: {e}")

                if pdf_state_key in st.session_state:
                    col_dl_pdf, col_del_pdf = st.columns([4, 1])
                    with col_dl_pdf:
                        st.download_button(
                            label=f"⬇️ Descargar {st.session_state[pdf_name_key]}",
                            data=st.session_state[pdf_state_key],
                            file_name=st.session_state[pdf_name_key],
                            mime="application/pdf",
                            key=f"dl_{pdf_state_key}",
                            use_container_width=True,
                        )
                    with col_del_pdf:
                        if st.button("🗑️ Borrar PDF", key=f"del_{pdf_state_key}", use_container_width=True):
                            st.session_state.pop(pdf_state_key, None)
                            st.session_state.pop(pdf_name_key, None)
                            st.rerun()
                    
    st.divider()
    st.markdown("### Plantilla de Excel")   
    xlsx_state_key = f"xlsx_bytes_{id_pl}_{sem_exp}_{slug_dia}"
    xlsx_name_key = f"xlsx_name_{id_pl}_{sem_exp}_{slug_dia}"
    nombre_xlsx = f"plan_{id_pl}_sem{sem_exp}_{slug_dia}.xlsx"

    if st.button("📊 Generar Excel de la sesión", key="btn_gen_xlsx_sb"):
        try:
            buf_xlsx = io.BytesIO()
            xlsx_exp.exportar_sesion_supabase_excel(
                salida_xlsx=buf_xlsx,
                atleta=mapa_p[id_p],
                plan=plan_info,
                semana=sem_exp,
                dia=dia_exp,
                filas=filas_pdf,
                firma_equipo=firma_equipo,
            )
            st.session_state[xlsx_state_key] = buf_xlsx.getvalue()
            st.session_state[xlsx_name_key] = nombre_xlsx
            st.success("Excel generado correctamente.")
        except Exception as e:
            st.error(f"Error al generar el Excel: {e}")

    if xlsx_state_key in st.session_state:
        col_dl_xlsx, col_del_xlsx = st.columns([4, 1])
        with col_dl_xlsx:
            st.download_button(
                label=f"⬇️ Descargar {st.session_state[xlsx_name_key]}",
                data=st.session_state[xlsx_state_key],
                file_name=st.session_state[xlsx_name_key],
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key=f"dl_{xlsx_state_key}",
                use_container_width=True,
            )
        with col_del_xlsx:
            if st.button("🗑️ Borrar Excel", key=f"del_{xlsx_state_key}", use_container_width=True):
                st.session_state.pop(xlsx_state_key, None)
                st.session_state.pop(xlsx_name_key, None)
                st.rerun()

    claves_archivos = [
        k for k in st.session_state.keys()
        if k.startswith(("pdf_bytes_", "pdf_name_", "xlsx_bytes_", "xlsx_name_"))
    ]
    if claves_archivos:
        if st.button("🧹 Limpiar archivos temporales de la sesión", key="btn_limpiar_archivos_exp"):
            for k in claves_archivos:
                st.session_state.pop(k, None)
            st.rerun()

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
        st.divider()
    st.markdown("#### 💾 Guardar en el Historial del Atleta")
    try:
        perfiles_1rm = sb_db.obtener_perfiles()
        if perfiles_1rm:
            mapa_p1rm = {p["id"]: p["nombre"] for p in perfiles_1rm}
            id_p_1rm = st.selectbox(
                "Atleta",
                options=list(mapa_p1rm.keys()),
                format_func=lambda pid: mapa_p1rm[pid],
                key="sel_atleta_1rm"
            )
            ej_1rm = st.text_input("Ejercicio evaluado", placeholder="Ej: Sentadilla, Press Banca...", key="ej_1rm")

            if st.button("💾 Guardar registro de 1RM", type="primary"):
                if not ej_1rm.strip() or peso <= 0:
                    st.warning("Ingresa un ejercicio y un peso mayor a 0.")
                else:
                    sb_db.guardar_registro_1rm(id_p_1rm, ej_1rm, peso, reps, rm_1)
                    st.success(f"1RM de {rm_1:.1f} kg guardado para {mapa_p1rm[id_p_1rm]}.")
                    st.rerun()

            st.markdown("##### 📈 Historial registrado")
            hist = sb_db.obtener_registros_1rm(id_p_1rm)
            if hist:
                df_h = pd.DataFrame(hist)[["fecha", "ejercicio", "peso", "reps", "rm_estimado"]]
                df_h.columns = ["Fecha", "Ejercicio", "Peso (kg)", "Reps", "1RM (kg)"]
                st.dataframe(df_h, use_container_width=True, hide_index=True)
                if hist:
                    df_chart = pd.DataFrame(hist).copy()
                    df_chart["fecha"] = pd.to_datetime(df_chart["fecha"], errors="coerce")
                    df_chart = df_chart.dropna(subset=["fecha"]).sort_values("fecha")

                    ejercicios_hist = sorted(df_chart["ejercicio"].dropna().unique().tolist())
                    if ejercicios_hist:
                        ej_grafico = st.selectbox("Ver curva de progresión", ejercicios_hist, key="sel_ej_hist_1rm")
                        serie = (
                            df_chart[df_chart["ejercicio"] == ej_grafico]
                            .set_index("fecha")[["rm_estimado"]]
                        )
                        st.line_chart(serie, use_container_width=True)
            else:
                st.info("Este atleta aún no tiene registros históricos de 1RM.")
        else:
            st.info("Crea primero un perfil en la pestaña **👥 Perfiles** para guardar su historial de 1RM.")
    except Exception as e:
        st.error(f"Error al cargar historial de 1RM: {e}")





