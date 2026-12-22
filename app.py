"""
Sales Data Engineering - Dashboard dark premium (glassmorphism).
Ejecutar:
    pip install streamlit plotly pandas numpy
    streamlit run app.py

Notas:
- Requiere login (auth.py / usuarios.py).
- KPIs y gráfico de throughput se consultan desde Supabase (esquema public).
- Sparklines y latencia siguen siendo ilustrativos: TODO: reemplazar por series
  temporales reales de Supabase/Redpanda cuando estén disponibles.
"""
from __future__ import annotations

from datetime import datetime

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from auth import login_requerido
from src.supabase_db import query, query_one, row_counts

# -----------------------------------------------------------------------------
# Configuración (solo cuando app.py corre como script principal;
# si lo importa login.py, la config ya fue definida allí)
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    st.set_page_config(
        page_title="Sales Data Engineering",
        page_icon="▲",
        layout="wide",
        initial_sidebar_state="expanded",
    )

np.random.seed(42)


# -----------------------------------------------------------------------------
# Datos (Supabase real + mocks solo para lo que aún no existe en la BD)
# -----------------------------------------------------------------------------
DAYS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]


@st.cache_data(ttl=3600, show_spinner="Consultando Supabase...")
def load_supabase_data() -> dict:
    """Consulta métricas reales. Si Supabase falla, devuelve un dict vacío."""
    try:
        counts = row_counts()
        total = int(counts["filas"].sum())
        tablas = int(len(counts))
        fact_rows = int(counts.loc[counts["tabla"] == "fact_sales", "filas"].iloc[0])

        last_date = query_one("SELECT MAX(date_key) FROM public.fact_sales")

        errores = int(
            query_one(
                """
                SELECT COUNT(*) FROM public.fact_sales
                WHERE order_id IS NULL OR date_key IS NULL OR channel_key IS NULL
                   OR store_key IS NULL OR product_key IS NULL
                   OR sales_quantity IS NULL OR return_quantity IS NULL
                """
            )
            or 0
        )

        # TODO: reemplazar por serie temporal real (ingestas por día de la semana)
        # Por ahora derivamos un throughput reproducible desde la BD:
        by_day = query(
            """
            SELECT EXTRACT(ISODOW FROM date_key)::int AS dow, COUNT(*) AS filas
            FROM public.fact_sales
            GROUP BY dow
            ORDER BY dow
            """
        )
        tput = np.zeros(7, dtype=int)
        for _, row in by_day.iterrows():
            dow = int(row["dow"]) - 1  # 1=Lun .. 7=Dom
            tput[dow] = int(row["filas"])

        return {
            "ok": True,
            "counts": counts,
            "total": total,
            "tablas": tablas,
            "fact_rows": fact_rows,
            "last_date": str(last_date)[:10] if last_date else "—",
            "errores": errores,
            "throughput_a": tput,
            "throughput_b": (tput * 0.42).astype(int),  # TODO: serie real de procesado
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


SB = load_supabase_data()


@st.cache_data
def build_mock_data() -> dict:
    """Datos ilustrativos para lo que aún no existe en Supabase/Redpanda."""
    latency_teal = np.random.randint(120, 260, size=7)
    latency_purple = np.random.randint(60, 150, size=7)
    spark_total = np.linspace(980000, 1234567, 18) + np.random.randint(-25000, 25000, 18)
    spark_tablas = np.array([3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5])
    spark_ejecucion = np.array([12, 10, 9, 8, 8, 7, 6, 6, 5, 5, 4, 4, 3, 3, 2, 2, 2, 2])
    spark_errores = np.array([6, 5, 4, 4, 3, 3, 2, 2, 1, 1, 1, 0, 0, 1, 0, 0, 0, 0])
    return {
        "latency_teal": latency_teal,
        "latency_purple": latency_purple,
        "spark_total": spark_total,
        "spark_tablas": spark_tablas,
        "spark_ejecucion": spark_ejecucion,
        "spark_errores": spark_errores,
    }


MOCK = build_mock_data()

if SB["ok"]:
    DATA = {
        **MOCK,
        "days": DAYS,
        "throughput_a": SB["throughput_a"],
        "throughput_b": SB["throughput_b"],
        "kpi_total": f"{SB['total']:,}",
        "kpi_tablas": str(SB["tablas"]),
        "kpi_last": SB["last_date"],
        "kpi_errores": str(SB["errores"]),
        "kpi_delta": f"{SB['fact_rows']:,} en hechos",
    }
else:
    DATA = {
        **MOCK,
        "days": DAYS,
        "throughput_a": np.random.randint(120, 260, size=7),
        "throughput_b": np.random.randint(80, 200, size=7),
        "kpi_total": "1,234,567",
        "kpi_tablas": "5",
        "kpi_last": st.session_state.get("last_run", "Hace 2h"),
        "kpi_errores": "0",
        "kpi_delta": "+12.5%",
    }


# -----------------------------------------------------------------------------
# Estado
# -----------------------------------------------------------------------------
if "last_run" not in st.session_state:
    st.session_state.last_run = "Hace 2h"  # TODO: reemplazar por timestamp real de pipeline
if "pipeline_runs" not in st.session_state:
    st.session_state.pipeline_runs = 0


# -----------------------------------------------------------------------------
# CSS (glassmorphism dark premium)
# -----------------------------------------------------------------------------
def inject_css() -> None:
    st.markdown(
        """
<style>
/* Librerías CSS externas (CDN) - se cargan antes de nuestros estilos para poder override */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
@import url('https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css');
@import url('https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css');
@import url('https://cdn.jsdelivr.net/npm/animate.css@4.1.1/animate.min.css');

:root {
  --bg-primary: #0a0f1a;
  --bg-secondary: #0f172a;
  --bg-card: #111827;
  --border-card: rgba(255,255,255,0.08);
  --text-primary: #f1f5f9;
  --text-secondary: #94a3b8;
  --accent: #14b8a6;
  --accent-bright: #2dd4bf;
  --purple: #8b5cf6;
  --success: #22c55e;
  --blue: #3b82f6;
}

html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }

/* Fondo general + glow teal superior derecho */
.stApp {
  background: radial-gradient(600px circle at 92% 8%, rgba(20,184,166,0.18) 0%, transparent 62%),
              linear-gradient(180deg, #0a0f1a 0%, #0b1220 100%);
  color: var(--text-primary);
}
[data-testid="stAppViewContainer"] { background: transparent; }
[data-testid="stHeader"] { background: rgba(10, 15, 26, 0.35); backdrop-filter: blur(8px); }
/* Resetea el centrado del login cuando el dashboard se muestra dentro de login.py */
.block-container {
  display: block !important;
  align-items: initial !important;
  justify-content: initial !important;
  min-height: auto !important;
  padding: 2rem 2rem 2.5rem 2rem;
  max-width: 1600px;
}

/* Sidebar */
[data-testid="stSidebar"] {
  background: #0a0f1a;
  border-right: 1px solid rgba(255,255,255,0.06);
  min-width: 280px;
  max-width: 320px;
}
[data-testid="stSidebar"] > div:first-child { padding-top: 1.2rem; }

.sb-logo { display:flex; align-items:center; gap:10px; padding:0.2rem 0.2rem 1.2rem 0.2rem; margin-bottom:0.6rem; border-bottom:1px solid rgba(255,255,255,0.06); }
.sb-logo-mark { width:34px; height:34px; border-radius:10px; background:rgba(20,184,166,0.12); color:#14b8a6; display:flex; align-items:center; justify-content:center; font-size:1rem; box-shadow:0 0 0 1px rgba(20,184,166,0.25), 0 8px 24px rgba(20,184,166,0.18); }
.sb-logo-text { font-weight:700; font-size:0.98rem; color:#f1f5f9; line-height:1.2; }
.sb-section { font-size:0.68rem; letter-spacing:0.12em; color:#94a3b8; font-weight:700; margin:1rem 0 0.8rem 0.2rem; text-transform:uppercase; }

/* Project status */
.status-list { position:relative; display:flex; flex-direction:column; gap:10px; margin-bottom:1.2rem; }
.status-list::before { content:''; position:absolute; left:23px; top:14px; bottom:14px; width:2px; background:rgba(255,255,255,0.08); }
.status-card { position:relative; display:flex; align-items:center; gap:12px; padding:14px; border-radius:12px; background:rgba(255,255,255,0.03); border:1px solid rgba(255,255,255,0.06); color:#e2e8f0; font-size:0.86rem; z-index:1; }
.status-icon { width:22px; height:22px; border-radius:999px; display:inline-flex; align-items:center; justify-content:center; font-size:0.72rem; flex:0 0 22px; }
.status-icon.done { background:rgba(34,197,94,0.16); color:#22c55e; box-shadow:0 0 0 1px rgba(34,197,94,0.25); }
.status-icon.active { background:rgba(20,184,166,0.14); color:#2dd4bf; box-shadow:0 0 0 1px rgba(20,184,166,0.25); }
.status-card.active { border:1px solid rgba(45,212,191,0.55); box-shadow:0 0 0 1px rgba(20,184,166,0.25), 0 0 24px rgba(20,184,166,0.18); background:rgba(20,184,166,0.06); }

/* Nav */
.nav-item { display:flex; align-items:center; gap:10px; padding:10px; margin:2px 0; border-radius:10px; color:#94a3b8; font-size:0.9rem; transition:all 0.2s ease; }
.nav-item:hover { color:#14b8a6; background:rgba(20,184,166,0.08); }
.nav-item.active { color:#2dd4bf; background:rgba(20,184,166,0.10); }

.sb-user { margin-top:2rem; padding-top:1rem; border-top:1px solid rgba(255,255,255,0.06); display:flex; align-items:center; gap:10px; color:#cbd5e1; font-size:0.9rem; }
.sb-avatar { width:34px; height:34px; border-radius:999px; background:linear-gradient(135deg, #14b8a6, #3b82f6); display:flex; align-items:center; justify-content:center; font-weight:700; color:#042f2e; font-size:0.78rem; }

/* Header */
.main-title { font-size:2.5rem; font-weight:800; color:#f1f5f9; margin:0 0 0.35rem 0; line-height:1.1; letter-spacing:-0.02em; }
.main-subtitle { color:#94a3b8; font-size:1rem; margin:0; max-width:900px; }

/* Botones */
.stButton > button { border-radius:10px; padding:0.72rem 1.1rem; font-weight:700; font-family:'Inter', sans-serif; transition:all 0.2s ease; }
button[kind="primary"] { background:#14b8a6 !important; color:#062b27 !important; border:1px solid #14b8a6 !important; }
button[kind="primary"]:hover { background:#2dd4bf !important; border-color:#2dd4bf !important; transform:translateY(-1px); box-shadow:0 8px 24px rgba(20,184,166,0.25); }
button[kind="secondary"] { background:transparent !important; color:#e2e8f0 !important; border:1px solid rgba(255,255,255,0.18) !important; }
button[kind="secondary"]:hover { border-color:rgba(255,255,255,0.35) !important; background:rgba(255,255,255,0.04) !important; }
[data-testid="stDownloadButton"] > button { background:transparent; color:#e2e8f0; border:1px solid rgba(255,255,255,0.18); border-radius:10px; padding:0.72rem 1.1rem; font-weight:600; width:100%; }
[data-testid="stDownloadButton"] > button:hover { border-color:rgba(255,255,255,0.35); background:rgba(255,255,255,0.04); }

/* Tags */
.tags-row { display:flex; flex-wrap:wrap; gap:10px; margin:1.1rem 0 1.6rem 0; }
.tag-pill { background:rgba(20,184,166,0.10); border:1px solid rgba(20,184,166,0.30); color:#99f6e4; border-radius:999px; padding:6px 14px; font-size:0.8rem; font-weight:500; }

/* KPI cards */
.kpi-card { background:#111827; border:1px solid rgba(255,255,255,0.08); border-radius:14px; padding:20px; min-height:170px; transition:transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease; }
.kpi-card:hover { transform:translateY(-3px); box-shadow:0 12px 30px rgba(20,184,166,0.08); border-color:rgba(20,184,166,0.22); }
.kpi-label { color:#94a3b8; font-size:0.85rem; margin-bottom:10px; }
.kpi-value-row { display:flex; align-items:baseline; gap:10px; margin-bottom:6px; }
.kpi-value { color:#f1f5f9; font-size:2rem; font-weight:800; line-height:1; }
.kpi-value.green { color:#22c55e; }
.kpi-delta { color:#22c55e; font-size:0.85rem; font-weight:600; }

/* Feature cards */
.feature-card { background:rgba(30,41,59,0.5); backdrop-filter:blur(10px); -webkit-backdrop-filter:blur(10px); border:1px solid rgba(255,255,255,0.08); border-radius:14px; padding:20px; min-height:120px; min-width:0; transition:transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease; }
.feature-card:hover { transform:translateY(-3px); box-shadow:0 12px 30px rgba(20,184,166,0.10); border-color:rgba(20,184,166,0.20); }
.feature-row { display:flex; align-items:flex-start; gap:14px; }
.feature-icon { width:48px; height:48px; min-width:48px; border-radius:12px; background:rgba(20,184,166,0.15); color:#2dd4bf; display:flex; align-items:center; justify-content:center; font-size:1.25rem; }
.feature-title { color:#f1f5f9; font-size:1.05rem; font-weight:700; margin:0 0 4px 0; white-space:nowrap; }
.feature-desc { color:#94a3b8; font-size:0.9rem; margin:0; line-height:1.45; }

/* Chart cards */
.chart-card { background:#111827; border:1px solid rgba(255,255,255,0.08); border-radius:14px; padding:18px 18px 8px 18px; transition:transform 0.25s ease, box-shadow 0.25s ease; }
.chart-card:hover { transform:translateY(-2px); box-shadow:0 10px 28px rgba(20,184,166,0.06); }
.chart-title { color:#f1f5f9; font-size:1.05rem; font-weight:700; margin:0 0 6px 4px; }

/* Integración Bootstrap (utilidades + iconos) sobre el tema dark */
.badge { font-weight: 600; }
.bi { display: inline-block; }

/* Nav del sidebar con iconos Bootstrap */
.nav-item .bi { font-size: 1.05rem; line-height: 1; }

/* Botones Bootstrap si se usan en bloques HTML */
.btn-teal {
  background: #14b8a6;
  color: #062b27;
  border: 1px solid #14b8a6;
  border-radius: 10px;
  font-weight: 700;
  padding: 0.6rem 1rem;
  transition: all 0.2s ease;
}
.btn-teal:hover { background: #2dd4bf; transform: translateY(-1px); }
.btn-outline-dark {
  background: transparent;
  color: #e2e8f0;
  border: 1px solid rgba(255,255,255,0.18);
}
.btn-outline-dark:hover { border-color: rgba(255,255,255,0.35); background: rgba(255,255,255,0.04); }

/* Animaciones de entrada (animate.css) */
.animate__animated.animate__fadeInUp { animation-duration: 0.6s; }

/* Limpieza */
#MainMenu {visibility:hidden;}
footer {visibility:hidden;}
[data-testid="stDecoration"] {display:none;}
p, label, .stMarkdown { color:#e2e8f0; }

/* Responsive */
@media (max-width: 900px) {
  .main-title { font-size:2rem; }
  .block-container { padding:1rem; }
  [data-testid="stSidebar"] { min-width:240px; max-width:100%; }
  .feature-title { white-space:normal; }
}
</style>
""",
        unsafe_allow_html=True,
    )


# -----------------------------------------------------------------------------
# Helpers de gráficos
# -----------------------------------------------------------------------------
def _hex_to_rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


def sparkline(values: np.ndarray, color: str) -> go.Figure:
    fill = _hex_to_rgba(color, 0.12) if color.startswith("#") else color
    fig = go.Figure(
        go.Scatter(
            y=values,
            mode="lines",
            line=dict(color=color, width=2),
            fill="tozeroy",
            fillcolor=fill,
            hoverinfo="skip",
        )
    )
    fig.update_layout(
        height=46,
        margin=dict(l=0, r=0, t=8, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        showlegend=False,
    )
    return fig


def build_throughput_chart(days: list[str], a: np.ndarray, b: np.ndarray) -> go.Figure:
    fig = go.Figure()
    fig.add_bar(name="Ingesta", x=days, y=a, marker_color="#14b8a6", marker_line_width=0)
    fig.add_bar(name="Procesado", x=days, y=b, marker_color="#8b5cf6", marker_line_width=0)
    fig.update_layout(
        barmode="group",
        height=320,
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(color="#94a3b8")),
        font=dict(family="Inter", color="#94a3b8"),
        bargap=0.28,
    )
    fig.update_xaxes(showgrid=False, tickfont=dict(color="#94a3b8"))
    fig.update_yaxes(showgrid=True, gridcolor="rgba(148,163,184,0.10)", zeroline=False, tickfont=dict(color="#94a3b8"))
    return fig


def build_latency_chart(days: list[str], teal: np.ndarray, purple: np.ndarray) -> go.Figure:
    fig = go.Figure()
    fig.add_scatter(
        name="Latencia p50",
        x=days,
        y=teal,
        mode="lines+markers",
        line=dict(color="#14b8a6", width=3),
        marker=dict(size=7, color="#14b8a6"),
        fill="tozeroy",
        fillcolor="rgba(20,184,166,0.12)",
    )
    fig.add_scatter(
        name="Latencia p95",
        x=days,
        y=purple,
        mode="lines",
        line=dict(color="#8b5cf6", width=2, dash="dash"),
    )
    fig.update_layout(
        height=320,
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(color="#94a3b8")),
        font=dict(family="Inter", color="#94a3b8"),
    )
    fig.update_xaxes(showgrid=False, tickfont=dict(color="#94a3b8"))
    fig.update_yaxes(showgrid=True, gridcolor="rgba(148,163,184,0.10)", zeroline=False, tickfont=dict(color="#94a3b8"))
    return fig


# -----------------------------------------------------------------------------
# Secciones de UI
# -----------------------------------------------------------------------------
def render_sidebar() -> None:
    with st.sidebar:
        st.markdown(
            """
<div class="sb-logo animate__animated animate__fadeIn">
  <div class="sb-logo-mark"><i class="bi bi-triangle-fill"></i></div>
  <div class="sb-logo-text">Sales Data<br/>Engineering</div>
</div>
<div class="sb-section">Project Status</div>
<div class="status-list">
  <div class="status-card"><span class="status-icon done">✓</span><span>Paso 1: Extracción</span></div>
  <div class="status-card"><span class="status-icon done">✓</span><span>Paso 2: Transformación</span></div>
  <div class="status-card"><span class="status-icon done">✓</span><span>Paso 3: Carga en la nube</span></div>
  <div class="status-card active"><span class="status-icon active">⏳</span><span>Paso 4: Dashboard</span></div>
</div>
<div class="sb-section">Navegación</div>
<div class="nav-item active"><i class="bi bi-house-door-fill"></i> <span>Overview</span></div>
<div class="nav-item"><i class="bi bi-diagram-3"></i> <span>Pipelines</span></div>
<div class="nav-item"><i class="bi bi-folder2-open"></i> <span>Datasets</span></div>
<div class="nav-item"><i class="bi bi-broadcast"></i> <span>Monitoring</span></div>
<div class="nav-item"><i class="bi bi-gear"></i> <span>Settings</span></div>
<div class="sb-user">
  <div class="sb-avatar">AU</div>
  <div>Admin User</div>
</div>
""",
            unsafe_allow_html=True,
        )


def render_header() -> None:
    left, right = st.columns([3.2, 1.2])
    with left:
        st.markdown(
            """
<div>
  <h1 class="main-title">Sales Data Engineering</h1>
  <p class="main-subtitle">Plataforma de ingeniería de datos para extracción, transformación, procesamiento y análisis de ventas</p>
</div>
""",
            unsafe_allow_html=True,
        )
    with right:
        b1, b2 = st.columns(2)
        with b1:
            report = pd.DataFrame(
                {
                    "metrica": ["Registros totales", "Tablas activas", "Última fecha de datos", "Errores de calidad"],
                    "valor": [
                        DATA["kpi_total"],
                        DATA["kpi_tablas"],
                        DATA["kpi_last"],
                        DATA["kpi_errores"],
                    ],
                    "timestamp": [datetime.now().isoformat(timespec="seconds")] * 4,
                }
            )
            st.download_button(
                "Export Report",
                data=report.to_csv(index=False).encode("utf-8"),
                file_name="sales_data_report.csv",
                mime="text/csv",
                use_container_width=True,
            )
        with b2:
            if st.button("▶ Run Pipeline", type="primary", use_container_width=True):
                # TODO: disparar pipeline real (ETL / Redpanda / Databricks job)
                st.session_state.pipeline_runs += 1
                st.session_state.last_run = "Hace 0 min"
                st.toast("✅ Pipeline ejecutado", icon="✅")


def render_tags() -> None:
    tags = ["Python", "ETL / ELT", "SQL Server / Supabase", "Redpanda", "Databricks", "Delta Lake"]
    pills = "".join([f'<span class="tag-pill">{t}</span>' for t in tags])
    st.markdown(f'<div class="tags-row">{pills}</div>', unsafe_allow_html=True)


def render_kpis() -> None:
    kpis = [
        {
            "label": "Registros totales",
            "value": DATA["kpi_total"],
            "delta": DATA["kpi_delta"],
            "value_class": "",
            "spark": DATA["spark_total"],
            "color": "#14b8a6",
        },
        {
            "label": "Tablas activas",
            "value": DATA["kpi_tablas"],
            "delta": "",
            "value_class": "",
            "spark": DATA["spark_tablas"],
            "color": "#3b82f6",
        },
        {
            "label": "Última fecha de datos",
            "value": DATA["kpi_last"],
            "delta": "",
            "value_class": "",
            "spark": DATA["spark_ejecucion"],
            "color": "#94a3b8",
        },
        {
            "label": "Errores de calidad",
            "value": DATA["kpi_errores"],
            "delta": "",
            "value_class": "green" if DATA["kpi_errores"] == "0" else "",
            "spark": DATA["spark_errores"],
            "color": "#14b8a6",
        },
    ]

    cols = st.columns(4, gap="medium")
    for col, kpi in zip(cols, kpis):
        with col:
            delta_html = f'<span class="kpi-delta">{kpi["delta"]}</span>' if kpi["delta"] else ""
            st.markdown(
                f"""
<div class="kpi-card">
  <div class="kpi-label">{kpi["label"]}</div>
  <div class="kpi-value-row">
    <div class="kpi-value {kpi["value_class"]}">{kpi["value"]}</div>
    {delta_html}
  </div>
</div>
""",
                unsafe_allow_html=True,
            )
            st.plotly_chart(sparkline(kpi["spark"], kpi["color"]), use_container_width=True, config={"displayModeBar": False})


def render_feature_cards() -> None:
    cols = st.columns(3, gap="medium")
    cards = [
        ("<i class='bi bi-gear-wide-connected'></i>", "Batch", "Datos históricos, validación"),
        ("<i class='bi bi-lightning-charge-fill'></i>", "Streaming", "Eventos en tiempo real"),
        ("<i class='bi bi-layers'></i>", "Medallion", "Capas Bronze, Silver y Gold"),
    ]
    for col, (icon, title, desc) in zip(cols, cards):
        with col:
            st.markdown(
                f"""
<div class="feature-card">
  <div class="feature-row">
    <div class="feature-icon">{icon}</div>
    <div>
      <h3 class="feature-title">{title}</h3>
      <p class="feature-desc">{desc}</p>
    </div>
  </div>
</div>
""",
                unsafe_allow_html=True,
            )


def render_charts() -> None:
    c1, c2 = st.columns(2, gap="medium")

    with c1:
        st.markdown('<div class="chart-card"><div class="chart-title">Pipeline Throughput</div>', unsafe_allow_html=True)
        # TODO: reemplazar por métricas reales de throughput (Redpanda/Databricks/Supabase jobs)
        st.plotly_chart(
            build_throughput_chart(DATA["days"], DATA["throughput_a"], DATA["throughput_b"]),
            use_container_width=True,
            config={"displayModeBar": False},
        )
        st.markdown("</div>", unsafe_allow_html=True)

    with c2:
        st.markdown('<div class="chart-card"><div class="chart-title">Data Latency</div>', unsafe_allow_html=True)
        # TODO: reemplazar por latencias reales p50/p95 del pipeline
        st.plotly_chart(
            build_latency_chart(DATA["days"], DATA["latency_teal"], DATA["latency_purple"]),
            use_container_width=True,
            config={"displayModeBar": False},
        )
        st.markdown("</div>", unsafe_allow_html=True)


# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------
def main() -> None:
    inject_css()

    # --- Autenticación ---
    # Si se entra desde login.py, la sesión ya está activa (auth/autenticado=True).
    # Si se ejecuta app.py directo, se usa el login de auth.py como respaldo.
    autenticado = bool(st.session_state.get("auth") or st.session_state.get("autenticado"))
    if not autenticado:
        if not login_requerido():
            st.stop()
    else:
        # Sesión ya activa (viene de login.py): mostrar botón cerrar sesión en sidebar
        with st.sidebar:
            st.caption(f"Sesión: {st.session_state.get('usuario', '')}")
            if st.button("Cerrar sesión", key="logout_sidebar_main", use_container_width=True):
                st.session_state.clear()
                st.rerun()

    # Aviso si Supabase no respondió y estamos usando datos ilustrativos
    if not SB["ok"]:
        st.warning(
            "No se pudo conectar con Supabase; se muestran datos ilustrativos. "
            f"Detalle: {SB['error']}"
        )

    render_sidebar()
    render_header()
    render_tags()
    render_kpis()
    st.markdown("<div style='height: 0.4rem'></div>", unsafe_allow_html=True)
    render_feature_cards()
    st.markdown("<div style='height: 1rem'></div>", unsafe_allow_html=True)
    render_charts()
    st.caption(f"Datos: {'Supabase (esquema public)' if SB['ok'] else 'mock · SUPABASE caído'} · Sesión: {st.session_state.get('usuario', '')}")


if __name__ == "__main__":
    main()
