"""Dashboard principal de Sales Data Engineering."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from auth import login_requerido
from src.ui import inject_global_styles, render_header

st.set_page_config(
    page_title="Sales Data Engineering",
    page_icon="📊",
    layout="wide",
)

# --- Diseño (HTML/CSS/JS) ---
inject_global_styles()

# --- Autenticación ---
if not login_requerido():
    st.stop()

render_header()

LOGO = Path(__file__).resolve().parent / "assets" / "logo.png"


# --- Datos reales desde Supabase (cacheados 1 hora) ---
@st.cache_data(ttl=3600, show_spinner="Consultando tablas en Supabase...")
def cargar_resumen() -> tuple[pd.DataFrame, int, object]:
    from src.supabase_db import query_one, row_counts

    counts = row_counts()
    total = int(counts["filas"].sum())
    last_date = query_one("SELECT MAX(date_key) FROM public.fact_sales")
    return counts, total, last_date


@st.cache_data(ttl=3600)
def errores_calidad() -> int:
    from src.supabase_db import query_one

    valor = query_one(
        """
        SELECT COUNT(*) FROM public.fact_sales
        WHERE order_id IS NULL OR date_key IS NULL OR channel_key IS NULL
           OR store_key IS NULL OR product_key IS NULL
           OR sales_quantity IS NULL OR return_quantity IS NULL
        """
    )
    return int(valor or 0)


try:
    counts, total, last_date = cargar_resumen()
    fact_rows = int(counts.loc[counts["tabla"] == "fact_sales", "filas"].iloc[0])
    errores = errores_calidad()
except ModuleNotFoundError as e:
    st.error(f"Falta una librería: {e}")
    st.code("python -m pip install psycopg2-binary")
    st.stop()
except Exception as e:
    st.error(f"No se pudo consultar Supabase: {e}")
    st.code("Revisa el archivo .env (DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD).")
    st.stop()


# --- Header con logo y navegación ---
col_logo, col_nav = st.columns([1, 8])

with col_logo:
    if LOGO.exists():
        st.image(str(LOGO), width=64)
    st.caption("v2.0")

with col_nav:
    st.caption(
        "Proyecto paso a paso: extracción → transformación → carga → análisis. "
        "Arquitectura Medallion (Bronze/Silver/Gold)."
    )

    # --- KPIs en la parte superior (datos reales) ---
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    with kpi1:
        st.metric("Registros totales", f"{total:,}", f"{fact_rows:,} en hechos")
    with kpi2:
        st.metric("Tablas activas", str(len(counts)), "1 hecho + 4 dims")
    with kpi3:
        st.metric("Última fecha", str(last_date)[:10], "fin del calendario")
    with kpi4:
        st.metric(
            "Errores de calidad",
            str(errores),
            "✅ OK" if errores == 0 else f"⚠️ {errores:,}",
        )

    nav = st.tabs(["📊 Dashboard", "🔄 ETL Pipeline", "📁 Datos", "⚙️ Config"])


# --- Contenido principal en 2 columnas ---
with nav[0]:
    main_col, side_col = st.columns([3, 1])

    with main_col:
        st.subheader("Filas por tabla")
        st.bar_chart(counts.set_index("tabla")["filas"])
        st.caption("Fuente: consulta directa a Supabase (esquema `public`).")

    with side_col:
        st.subheader("Arquitectura")
        st.markdown(
            """
**Batch**
1. Extracción (CSV / SQL Server)
2. Transformación y validación
3. Carga (Bronze → Silver → Gold)
4. Visualización (Streamlit)

**Streaming (planificado)**
1. Evento de venta → Redpanda
2. Spark Structured Streaming
3. Delta Lake
4. Dashboard
"""
        )


with nav[1]:
    st.subheader("ETL Pipeline")
    st.success("Paso 1: Extracción ✅")
    st.success("Paso 2: Transformación ✅")
    st.success("Paso 3: Carga en la nube ✅")
    st.info("Paso 4: Dashboard ⏳")

    st.caption("Ejecución local del pipeline:")
    st.code(
        "python -m etl.extract\n"
        "python -m etl.transform\n"
        "python -m etl.validation",
        language="powershell",
    )
    st.info(
        "Última validación completa: **21/21 checks OK** "
        "(conteos, nulos, duplicados, FK y reglas de negocio)."
    )

    if st.button("Ejecutar validación completa ahora", type="primary"):
        try:
            from etl.validation import ejecutar_validacion

            with st.spinner("Ejecutando 21 checks en Supabase..."):
                reporte = ejecutar_validacion()
            ok = int((reporte["estado"] == "OK").sum())
            st.dataframe(reporte, use_container_width=True, hide_index=True)
            if ok == len(reporte):
                st.success(f"Validación correcta: {ok}/{len(reporte)} checks OK")
            else:
                st.warning(f"Revisar {len(reporte) - ok} checks")
        except Exception as e:
            st.error(f"No se pudo validar: {e}")


with nav[2]:
    st.subheader("Fuentes de datos (Supabase)")
    st.dataframe(counts, use_container_width=True, hide_index=True)

    from src.supabase_db import sample

    with st.expander("Vista previa: fact_sales (primeras 10 filas)"):
        st.dataframe(sample("fact_sales", 10), use_container_width=True)
    with st.expander("Vista previa: dim_product (primeras 10 filas)"):
        st.dataframe(sample("dim_product", 10), use_container_width=True)


with nav[3]:
    st.subheader("Configuración")
    from src.config import DB_HOST, DB_NAME, DB_PORT, DB_USER

    st.markdown(
        f"""
- **Host:** `{DB_HOST}`
- **Puerto:** `{DB_PORT}`
- **Base de datos:** `{DB_NAME}`
- **Usuario:** `{DB_USER}`
- **Contraseña:** `••••••••` (oculta, leída desde `.env`)
"""
    )
    st.caption("El archivo `.env` está ignorado por Git, así que nunca se sube la contraseña.")
    st.code(
        "DB_HOST=...\nDB_PORT=5432\nDB_NAME=postgres\nDB_USER=...\nDB_PASSWORD=...",
        language="text",
    )
