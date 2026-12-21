"""Utilidades de interfaz: HTML/CSS/JS + Bootstrap para el dashboard de Streamlit."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import streamlit as st
from streamlit.components.v1 import html as components_html


ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

BOOTSTRAP_CSS = "https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css"
BOOTSTRAP_ICONS = "https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css"
BOOTSTRAP_JS = "https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"


@lru_cache(maxsize=None)
def _asset(name: str) -> str:
    path = ASSETS_DIR / name
    if not path.exists():
        raise FileNotFoundError(f"No se encontró el asset: {path}")
    return path.read_text(encoding="utf-8")


def inject_global_styles() -> None:
    """Inyecta CSS global en la app de Streamlit."""
    st.markdown(f"<style>{_asset('style.css')}</style>", unsafe_allow_html=True)


def render_header() -> None:
    """Renderiza el encabezado HTML con Bootstrap, CSS y JS embebidos."""
    document = f"""
<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <link href="{BOOTSTRAP_CSS}" rel="stylesheet" />
  <link href="{BOOTSTRAP_ICONS}" rel="stylesheet" />
  <style>{_asset('style.css')}</style>
</head>
<body>
  {_asset('header.html')}
  <script src="{BOOTSTRAP_JS}"></script>
  <script>{_asset('script.js')}</script>
</body>
</html>
"""
    components_html(document, width=1180, height=400, scrolling=False)
