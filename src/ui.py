"""Utilidades de interfaz: HTML/CSS/JS para el dashboard de Streamlit."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import streamlit as st
from streamlit.components.v1 import html as components_html


ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


@lru_cache(maxsize=None)
def _asset(name: str) -> str:
    path = ASSETS_DIR / name
    if not path.exists():
        raise FileNotFoundError(f"No se encontró el asset: {path}")
    return path.read_text(encoding="utf-8")


HERO_HTML = """
<div class="sd-wrap">
  <section class="sd-hero">
    <h1>📊 Sales Data Engineering</h1>
    <p>Plataforma de ingeniería de datos para extracción, transformación, procesamiento y análisis de ventas.</p>
    <div class="sd-badges">
      <span class="sd-badge">Python</span>
      <span class="sd-badge">ETL / ELT</span>
      <span class="sd-badge">SQL Server / Supabase</span>
      <span class="sd-badge">Redpanda</span>
      <span class="sd-badge">Databricks</span>
      <span class="sd-badge">Delta Lake</span>
    </div>
  </section>

  <div class="sd-schema-grid">
    <div class="sd-schema-card active" tabindex="0"
         data-detail="Batch: CSV/Supabase → ETL → Medallion (Bronze/Silver/Gold) → Dashboard.">
      <h3>⚙️ Batch</h3>
      <p>Datos históricos, validación y agregaciones.</p>
    </div>
    <div class="sd-schema-card" tabindex="0"
         data-detail="Streaming: evento de venta → Redpanda (Kafka API) → consumidor → Delta Lake.">
      <h3>⚡ Streaming</h3>
      <p>Eventos en tiempo real con Redpanda.</p>
    </div>
    <div class="sd-schema-card" tabindex="0"
         data-detail="Medallion: Bronze conserva, Silver limpia, Gold prepara datasets analíticos.">
      <h3>🥈 Medallion</h3>
      <p>Capas Bronze, Silver y Gold con Delta Lake.</p>
    </div>
  </div>

  <div id="sd-schema-output" class="sd-schema-output">
    Batch: CSV/Supabase → ETL → Medallion (Bronze/Silver/Gold) → Dashboard.
  </div>
</div>
"""


def inject_global_styles() -> None:
    """Inyecta CSS global en la app de Streamlit."""
    st.markdown(f"<style>{_asset('style.css')}</style>", unsafe_allow_html=True)


def render_header() -> None:
    """Renderiza el encabezado HTML con CSS y JS embebidos."""
    document = f"""
<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <style>{_asset('style.css')}</style>
</head>
<body>
  {HERO_HTML}
  <script>{_asset('script.js')}</script>
</body>
</html>
"""
    components_html(document, width=1180, height=320, scrolling=False)
