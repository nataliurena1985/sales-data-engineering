"""
📡 Salud del Streaming (Redpanda) - Sales Data Engineering
Monitor en tiempo real del topic ventas_stream.

Variables necesarias en .env:
    REDPANDA_BROKERS=seed-xxxx.cloud.redpanda.com:9092
    REDPANDA_USER=tu_usuario
    REDPANDA_PASSWORD=tu_password
    REDPANDA_TOPIC=ventas_stream
    REDPANDA_SASL_MECHANISM=SCRAM-SHA-256   # opcional (default SCRAM-SHA-256)
    REDPANDA_SECURITY_PROTOCOL=SASL_SSL      # opcional (default SASL_SSL)

Ejecución (desde la raíz del proyecto):
    python -m streamlit run login.py
    # Luego abrir "3_Streaming_Health" en la barra lateral de páginas.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv

# -----------------------------------------------------------------------------
# Carga de entorno (solo credenciales desde .env / variables de entorno)
# -----------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

BROKERS = os.getenv("REDPANDA_BROKERS", "").strip()
RDK_USER = os.getenv("REDPANDA_USER", "").strip()
RDK_PASSWORD = os.getenv("REDPANDA_PASSWORD", "").strip()
TOPIC = os.getenv("REDPANDA_TOPIC", "ventas_stream").strip() or "ventas_stream"
SASL_MECHANISM = os.getenv("REDPANDA_SASL_MECHANISM", "SCRAM-SHA-256").strip()
SECURITY_PROTOCOL = os.getenv("REDPANDA_SECURITY_PROTOCOL", "SASL_SSL").strip()

# Compatibilidad: st.fragment existe en Streamlit >= 1.33; 1.31 no lo trae.
_HAS_FRAGMENT = hasattr(st, "fragment")
if _HAS_FRAGMENT:
    _fragment = st.fragment
else:

    def _fragment(run_every=None):  # type: ignore[override]
        def _wrap(fn):
            return fn

        return _wrap


# -----------------------------------------------------------------------------
# Import seguro de kafka-python (evita colisión con la carpeta local ./kafka)
# -----------------------------------------------------------------------------
def _import_kafka_consumer():
    """Importa KafkaConsumer evitando que la carpeta local 'kafka/' lo sombree."""
    root_str = str(ROOT)
    removed: list[tuple[int, str]] = []
    for i in range(len(sys.path) - 1, -1, -1):
        pth = sys.path[i]
        if pth in ("", ".", root_str):
            removed.append((i, pth))
            sys.path.pop(i)

    # Si la carpeta local 'kafka/' ya fue importada, la quitamos temporalmente.
    saved = {name: mod for name, mod in list(sys.modules.items()) if name == "kafka" or name.startswith("kafka.")}
    for name in saved:
        del sys.modules[name]
    try:
        from kafka import KafkaConsumer  # type: ignore
        try:
            from kafka.errors import KafkaError, NoBrokersAvailable  # type: ignore
        except Exception:
            from kafka.errors import KafkaError  # type: ignore

            class NoBrokersAvailable(KafkaError):  # type: ignore
                pass

        return KafkaConsumer, KafkaError, NoBrokersAvailable, None
    except Exception as exc:  # pragma: no cover
        # restaurar m?dulos locales si el real no est? disponible
        for name, mod in saved.items():
            sys.modules[name] = mod
        return None, Exception, Exception, exc
    finally:
        for i, pth in sorted(removed):
            sys.path.insert(i, pth)


KafkaConsumer, KafkaError, NoBrokersAvailable, _KAFKA_IMPORT_ERROR = _import_kafka_consumer()


# -----------------------------------------------------------------------------
# Estilos (Dark Premium Glassmorphism)
# -----------------------------------------------------------------------------
def inject_css() -> None:
    st.markdown(
        """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
  --bg-primary: #0a0f1a;
  --bg-card: rgba(17,24,39,0.72);
  --border-card: rgba(255,255,255,0.08);
  --text-primary: #f1f5f9;
  --text-secondary: #94a3b8;
  --accent: #14b8a6;
  --accent-bright: #2dd4bf;
  --success: #22c55e;
  --error: #ef4444;
}
html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }
.stApp {
  background: radial-gradient(700px 420px at 90% -5%, rgba(20,184,166,0.12), transparent 65%), #0a0f1a !important;
  color: var(--text-primary);
}
[data-testid="stAppViewContainer"] { background: transparent; }
[data-testid="stHeader"] { background: rgba(10,15,26,0.35); backdrop-filter: blur(8px); }
.block-container { padding: 2rem 2rem 2.5rem 2rem; max-width: 1400px; }

@keyframes fadeUp { from { opacity:0; transform: translateY(20px);} to { opacity:1; transform: translateY(0);} }
.fade-up { animation: fadeUp 0.6s ease both; }

.hero-title { font-size: 2.2rem; font-weight: 800; color: #f1f5f9; margin: 0 0 0.25rem 0; letter-spacing: -0.02em; }
.hero-sub { color: #94a3b8; font-size: 1rem; margin: 0 0 1.4rem 0; }

.glass-card {
  background: rgba(17,24,39,0.72);
  backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
  border: 1px solid rgba(255,255,255,0.08);
  border-radius: 14px; padding: 20px;
  box-shadow: 0 10px 30px rgba(0,0,0,0.25);
  transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
}
.glass-card:hover { transform: translateY(-3px); box-shadow: 0 16px 38px rgba(20,184,166,0.10); border-color: rgba(20,184,166,0.22); }
.kpi-label { color: #94a3b8; font-size: 0.85rem; margin-bottom: 8px; }
.kpi-value { color: #f1f5f9; font-size: 1.9rem; font-weight: 800; line-height: 1.1; }
.kpi-delta { margin-top: 8px; font-size: 0.85rem; font-weight: 600; }
.delta-ok { color: #22c55e; }
.delta-bad { color: #ef4444; }
.delta-muted { color: #94a3b8; }

.pill { display:inline-block; padding:5px 12px; border-radius:999px; font-size:0.78rem; font-weight:600;
  background: rgba(20,184,166,0.12); color:#2dd4bf; border:1px solid rgba(20,184,166,0.28); }
.section-title { color:#f1f5f9; font-size:1.05rem; font-weight:700; margin:0.2rem 0 0.8rem 0; }

.stButton > button { background:transparent; color:#e2e8f0; border:1px solid rgba(255,255,255,0.18); border-radius:10px; font-weight:600; }
.stButton > button:hover { border-color:#14b8a6; color:#2dd4bf; }
[data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; }
div[data-testid="stExpander"] { background: rgba(17,24,39,0.55); border: 1px solid rgba(255,255,255,0.08); border-radius: 12px; }
#MainMenu {visibility:hidden;} footer {visibility:hidden;}
</style>
""",
        unsafe_allow_html=True,
    )


# -----------------------------------------------------------------------------
# Conexión a Redpanda/Kafka
# -----------------------------------------------------------------------------
def _brokers_list() -> list[str]:
    return [b.strip() for b in BROKERS.split(",") if b.strip()]


@st.cache_resource(show_spinner=False)
def get_consumer() -> tuple[object | None, str | None]:
    """Crea y cachea el KafkaConsumer. Devuelve (consumer, error)."""
    if _KAFKA_IMPORT_ERROR is not None:
        return None, (
            "La librería `kafka-python` no está disponible. "
            "Instala con: `pip install kafka-python`."
        )
    if not BROKERS or not RDK_USER or not RDK_PASSWORD:
        return None, (
            "Faltan credenciales de Redpanda en el `.env` "
            "(REDPANDA_BROKERS, REDPANDA_USER, REDPANDA_PASSWORD)."
        )
    try:
        consumer = KafkaConsumer(
            TOPIC,
            bootstrap_servers=_brokers_list(),
            security_protocol=SECURITY_PROTOCOL,
            sasl_mechanism=SASL_MECHANISM,
            sasl_plain_username=RDK_USER,
            sasl_plain_password=RDK_PASSWORD,
            auto_offset_reset="latest",
            enable_auto_commit=True,
            consumer_timeout_ms=3000,
            value_deserializer=lambda v: v,
            group_id=f"st-health-{os.getpid()}",
        )
        return consumer, None
    except Exception as exc:
        msg = type(exc).__name__
        if NoBrokersAvailable is not Exception and isinstance(exc, NoBrokersAvailable):
            msg = "NoBrokersAvailable: no se pudo contactar el broker de Redpanda."
        elif KafkaError is not Exception and isinstance(exc, KafkaError):
            msg = f"Error de Kafka: {type(exc).__name__}."
        return None, f"No se pudo conectar a Redpanda ({msg})."


# -----------------------------------------------------------------------------
# Lectura y cálculos
# -----------------------------------------------------------------------------
def _parse_timestamp(value: object) -> datetime | None:
    """Parsea timestamp ISO8601 a datetime aware."""
    if value is None:
        return None
    try:
        raw = str(value).strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is None:
            dt = dt.astimezone()  # asume hora local si no trae tz
        return dt
    except Exception:
        return None


def _to_float(value: object) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except Exception:
        return None


def fetch_messages(consumer: object, max_messages: int = 20) -> tuple[list[dict], str | None]:
    """Lee hasta `max_messages` mensajes recientes. Devuelve (mensajes, error)."""
    rows: list[dict] = []
    try:
        batches = consumer.poll(timeout_ms=3000, max_records=max_messages)
        for _tp, messages in batches.items():
            for msg in messages:
                try:
                    payload = msg.value
                    if isinstance(payload, (bytes, bytearray)):
                        payload = payload.decode("utf-8", errors="replace")
                    data = json.loads(payload)
                    if isinstance(data, dict):
                        rows.append(data)
                except Exception:
                    continue
                if len(rows) >= max_messages:
                    break
            if len(rows) >= max_messages:
                break
    except Exception as exc:
        return [], f"Error leyendo mensajes ({type(exc).__name__})."

    def _key(r: dict):
        dt = _parse_timestamp(r.get("timestamp"))
        return dt or datetime.min.replace(tzinfo=timezone.utc)

    rows.sort(key=_key)
    return rows[-max_messages:], None


def compute_metrics(messages: list[dict]) -> dict:
    """Calcula KPIs reales a partir de los mensajes leídos."""
    now = datetime.now().astimezone()
    empty = {
        "last": None,
        "latency_s": None,
        "throughput": 0.0,
        "count": 0,
        "latency_series": pd.DataFrame(columns=["hora", "latencia_s", "producto"]),
        "table": pd.DataFrame(columns=["Producto", "Tienda", "Cantidad", "Monto", "Hora"]),
    }
    if not messages:
        return empty

    parsed = []
    for m in messages:
        ts = _parse_timestamp(m.get("timestamp"))
        latency = max((now - ts).total_seconds(), 0.0) if ts else None
        precio = _to_float(m.get("precio"))
        cantidad = _to_float(m.get("cantidad"))
        monto = (precio * cantidad) if (precio is not None and cantidad is not None) else _to_float(m.get("monto"))
        parsed.append(
            {
                "producto": str(m.get("producto", "—")),
                "tienda": str(m.get("tienda", "—")),
                "cantidad": cantidad,
                "precio": precio,
                "monto": monto,
                "timestamp": ts,
                "latency_s": latency,
            }
        )

    last = parsed[-1]
    valid_ts = [p["timestamp"] for p in parsed if p["timestamp"] is not None]
    throughput = 0.0
    if len(valid_ts) >= 2:
        window_s = max((max(valid_ts) - min(valid_ts)).total_seconds(), 1.0)
        throughput = len(valid_ts) * 60.0 / window_s
    elif len(valid_ts) == 1:
        throughput = float(len(parsed))

    latency_series = pd.DataFrame(
        [
            {
                "hora": p["timestamp"].strftime("%H:%M:%S") if p["timestamp"] else "—",
                "latencia_s": round(p["latency_s"], 2) if p["latency_s"] is not None else None,
                "producto": p["producto"],
            }
            for p in parsed
            if p["latency_s"] is not None
        ]
    )

    table = pd.DataFrame(
        [
            {
                "Producto": p["producto"],
                "Tienda": p["tienda"],
                "Cantidad": int(p["cantidad"]) if p["cantidad"] is not None and float(p["cantidad"]).is_integer() else p["cantidad"],
                "Monto": round(p["monto"], 2) if p["monto"] is not None else None,
                "Hora": p["timestamp"].strftime("%H:%M:%S") if p["timestamp"] else "—",
            }
            for p in reversed(parsed[-5:])
        ]
    )

    return {
        "last": last,
        "latency_s": last["latency_s"],
        "throughput": throughput,
        "count": len(parsed),
        "latency_series": latency_series,
        "table": table,
    }


# -----------------------------------------------------------------------------
# Render
# -----------------------------------------------------------------------------
def render_header() -> None:
    st.markdown(
        """
<div class="fade-up">
  <h1 class="hero-title">📡 Salud del Streaming (Redpanda)</h1>
  <p class="hero-sub">Monitor en tiempo real del topic <span class="pill">ventas_stream</span></p>
</div>
""",
        unsafe_allow_html=True,
    )


def render_connection_warning(message: str) -> None:
    st.warning(
        "No se pudieron leer datos en vivo desde Redpanda. "
        "Causas comunes: (1) el producer está apagado o no hay mensajes nuevos, "
        "(2) hay un incidente/conexión con Redpanda Cloud o faltan credenciales en `.env`. "
        f"\n\nDetalle: {message}"
    )
    if st.button("🔄 Reintentar", use_container_width=False):
        get_consumer.clear()
        st.rerun()


def render_kpis(metrics: dict) -> None:
    last = metrics["last"] or {}
    latency = metrics["latency_s"]
    throughput = metrics["throughput"]

    producto = str(last.get("producto", "—"))
    precio = last.get("precio")
    delta_precio = f"{precio:,.2f} €" if isinstance(precio, (int, float)) else "sin dato"

    if latency is None:
        lat_text = "—"
        lat_delta = "<span class='delta-muted'>sin timestamp</span>"
    else:
        lat_text = f"{latency:.2f} s"
        lat_delta = "<span class='delta-ok'>🟢 OK</span>" if latency < 10 else "<span class='delta-bad'>🔴 Alta</span>"

    c1, c2, c3 = st.columns(3, gap="medium")
    cards = [
        ("🛒 Última venta", producto, f"<span class='delta-muted'>{delta_precio}</span>"),
        ("⏱️ Latencia en vivo", lat_text, lat_delta),
        ("📊 Throughput", f"{throughput:.1f} / min", f"<span class='delta-muted'>{metrics['count']} mensajes leídos</span>"),
    ]
    for col, (label, value, delta_html) in zip([c1, c2, c3], cards):
        with col:
            st.markdown(
                f"""
<div class="glass-card fade-up">
  <div class="kpi-label">{label}</div>
  <div class="kpi-value">{value}</div>
  <div class="kpi-delta">{delta_html}</div>
</div>
""",
                unsafe_allow_html=True,
            )


def render_latency_chart(metrics: dict) -> None:
    st.markdown('<div class="section-title">Latencia end-to-end</div>', unsafe_allow_html=True)
    df = metrics["latency_series"]
    if df.empty:
        st.info("Aún no hay suficientes mensajes con timestamp para graficar la latencia.")
        return

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["hora"],
            y=df["latencia_s"],
            mode="lines+markers",
            name="Latencia (s)",
            line=dict(color="#14b8a6", width=3),
            marker=dict(size=7, color="#2dd4bf"),
            fill="tozeroy",
            fillcolor="rgba(20,184,166,0.12)",
            hovertemplate="<b>%{x}</b><br>Latencia: %{y:.2f} s<extra></extra>",
        )
    )
    fig.update_layout(
        height=340,
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", color="#94a3b8"),
        xaxis=dict(title="Hora (HH:MM:SS)", showgrid=False, tickfont=dict(color="#94a3b8")),
        yaxis=dict(title="Segundos", showgrid=True, gridcolor="rgba(148,163,184,0.10)", zeroline=False),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def render_table(metrics: dict) -> None:
    st.markdown('<div class="section-title">Últimas 5 ventas</div>', unsafe_allow_html=True)
    table = metrics["table"]
    if table.empty:
        st.info("Sin ventas para mostrar.")
        return
    st.dataframe(table, use_container_width=True, hide_index=True)


def render_technical() -> None:
    with st.expander("🔧 Información técnica"):
        st.code(
            "\n".join(
                [
                    f"Broker:  {BROKERS or '(no configurado)'}",
                    f"Topic:   {TOPIC}",
                    f"Protocolo: {SECURITY_PROTOCOL} / {SASL_MECHANISM}",
                    f"Usuario: {RDK_USER or '(no configurado)'}",
                    f"Último refresco: {datetime.now().astimezone().isoformat(timespec='seconds')}",
                ]
            ),
            language="text",
        )


# -----------------------------------------------------------------------------
# Auto-refresh (fallback si no hay st.fragment en esta versión de Streamlit)
# -----------------------------------------------------------------------------
def _auto_refresh_fallback(seconds: int = 5) -> None:
    if _HAS_FRAGMENT:
        return
    st.caption(f"Auto-refresh cada {seconds} s (fallback activo por versión de Streamlit).")
    st.components.v1.html(
        f"<script>setTimeout(function(){{window.parent.location.reload();}}, {seconds * 1000});</script>",
        height=0,
    )


# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------
@_fragment(run_every=5)
def render_live_panel() -> None:
    consumer, conn_error = get_consumer()
    if conn_error:
        render_connection_warning(conn_error)
        render_technical()
        return

    messages, read_error = fetch_messages(consumer, max_messages=20)
    if read_error:
        render_connection_warning(read_error)
        render_technical()
        return

    if not messages:
        render_connection_warning(
            "Conexión establecida, pero no llegaron mensajes nuevos en la ventana de lectura. "
            "Verifica que el producer esté enviando eventos al topic."
        )
        render_technical()
        return

    metrics = compute_metrics(messages)
    render_kpis(metrics)
    st.markdown("<div style='height:0.8rem'></div>", unsafe_allow_html=True)
    render_latency_chart(metrics)
    render_table(metrics)
    render_technical()


def main() -> None:
    st.set_page_config(
        page_title="Streaming Health | Sales Data Engineering",
        page_icon="📡",
        layout="wide",
    )
    inject_css()
    render_header()
    render_live_panel()
    _auto_refresh_fallback(5)


if __name__ == "__main__":
    main()
