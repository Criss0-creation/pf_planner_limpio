import html
import streamlit as st
import base64
import html
from pathlib import Path
import streamlit as st

def aplicar_estilos():
    st.markdown("""
    <style>
        .block-container {
            padding-top: 1.35rem;
            padding-bottom: 3rem;
            max-width: 1120px;
        }
        .pf-hero {
            background: linear-gradient(135deg, #111827 0%, #0f2922 100%);
            border: 1px solid rgba(16, 185, 129, 0.28);
            border-radius: 16px;
            padding: 1.15rem 1.35rem;
            margin-bottom: 0.9rem;
        }
        .pf-hero h1 {
            font-size: 1.45rem;
            margin: 0;
            letter-spacing: -0.02em;
            color: #f8fafc;
        }
        .pf-hero p {
            margin: 0.25rem 0 0;
            color: #94a3b8;
            font-size: 0.9rem;
        }
        .pf-badge {
            display: inline-block;
            padding: 0.16rem 0.55rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
            background: rgba(56, 189, 248, 0.14);
            color: #7dd3fc;
            border: 1px solid rgba(56, 189, 248, 0.28);
            margin-right: 0.35rem;
            margin-bottom: 0.25rem;
        }
        .pf-day-title {
            font-size: 0.95rem;
            font-weight: 700;
            color: #e2e8f0;
            margin: 0.95rem 0 0.45rem;
        }
        .pf-session-card {
            background: #121826;
            border: 1px solid rgba(148, 163, 184, 0.16);
            border-left: 3px solid #10b981;
            border-radius: 12px;
            padding: 0.72rem 0.95rem;
            margin-bottom: 0.35rem;
        }
        .pf-session-meta {
            color: #94a3b8;
            font-size: 0.84rem;
            font-variant-numeric: tabular-nums;
            margin-top: 0.15rem;
        }
        .pf-bib-card {
            background: #121826;
            border: 1px solid rgba(148, 163, 184, 0.16);
            border-radius: 14px;
            padding: 0.8rem;
            margin-bottom: 0.85rem;
        }
        .pf-img-placeholder {
            height: 150px;
            border-radius: 10px;
            background: #0b0f17;
            border: 1px dashed rgba(148, 163, 184, 0.25);
            display: flex;
            align-items: center;
            justify-content: center;
            color: #64748b;
            font-size: 0.82rem;
            margin-bottom: 0.55rem;
        }
        div[data-testid="stMetricValue"] {
            font-variant-numeric: tabular-nums;
        }
        button[data-baseweb="tab"] {
            font-weight: 600;
            padding-top: 0.65rem;
            padding-bottom: 0.65rem;
        }
        .pf-hero-flex {
            display: flex;
            align-items: center;
            gap: 1rem;
        }
        .pf-hero-brand {
            flex-shrink: 0;
            width: 112px;
            height: 112px;
            border-radius: 18px;
            background: radial-gradient(circle at center, rgba(16, 185, 129, 0.16) 0%, rgba(11, 15, 23, 0.9) 75%);
            border: 1px solid rgba(16, 185, 129, 0.35);
            display: flex;
            align-items: center;
            justify-content: center;
            overflow: hidden;
        }
        .pf-hero-logo {
            width: 100%;
            height: 100%;
            object-fit: contain;
            padding: 4px;
            filter: drop-shadow(0 0 8px rgba(16, 185, 129, 0.25));
        }
        .pf-hero-logo-fallback {
            font-weight: 800;
            color: #10b981;
            font-size: 1.25rem;
        }
        .pf-hero-copy h1 {
            margin-top: 0.2rem;
        }
        @media (max-width: 640px) {
            .pf-hero-flex {
                flex-direction: column;
                align-items: flex-start;
                gap: 0.75rem;
            }
            .pf-hero-brand {
                width: 96px;
                height: 96px;
            }
        }
    </style>
    """, unsafe_allow_html=True)

RUTA_LOGO_DEFAULT = Path("assets/logo_equipo.png")

def _logo_data_uri(ruta_logo: Path) -> str:
    if not ruta_logo.exists():
        return ""
    b64 = base64.b64encode(ruta_logo.read_bytes()).decode("utf-8")
    return f"data:image/png;base64,{b64}"

def render_hero(
    titulo: str,
    subtitulo: str,
    equipo: str = "Equipo PF",
    ruta_logo: Path = RUTA_LOGO_DEFAULT,
):
    uri = _logo_data_uri(ruta_logo)
    logo_html = (
        f'<img src="{uri}" alt="Logo equipo" class="pf-hero-logo" />'
        if uri
        else '<div class="pf-hero-logo-fallback">PF</div>'
    )
    st.markdown(
        f"""
        <div class="pf-hero pf-hero-flex">
            <div class="pf-hero-brand">{logo_html}</div>
            <div class="pf-hero-copy">
                <span class="pf-badge">{html.escape(equipo)}</span>
                <h1>{html.escape(titulo)}</h1>
                <p>{html.escape(subtitulo)}</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

def render_kpis(total_perfiles: int, total_planes: int, total_ejercicios: int, ultimo_1rm: str):
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Atletas", total_perfiles)
    c2.metric("Planes", total_planes)
    c3.metric("Ejercicios en nube", total_ejercicios)
    c4.metric("Último 1RM", ultimo_1rm)

