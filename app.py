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
render_header()
st.caption("Proyecto paso a paso: extracción → transformación → carga → análisis. Arquitectura Medallion (Bronze/Silver/Gold).")

# --- Autenticación ---
if not login_requerido():
    st.stop()

# --- Sidebar ---
with st.sidebar:
    st.header("Sales Data Engineering")
    st.write("**Flujos:** Batch + Streaming")
    st.write("**Fuentes:** Supabase (1 hecho + 4 dimensiones)")
    st.divider()
    st.write("**Estado del proyecto**")
    st.success("Paso 1: Extracción ✅")
    st.success("Paso 2: Transformación ✅")
    st.success("Paso 3: Carga en la nube ✅")
    st.info("Paso 4: Dashboard ⏳")

# --- Contenido principal ---
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Fuentes de datos (Supabase)")
    st.write("Los datos se consultan desde la base de datos de Supabase (nube).")

    try:
        from src.supabase_db import row_counts, sample
        from src.config import DB_HOST, DB_NAME, DB_USER

        with st.spinner("Consultando tablas en Supabase..."):
            counts = row_counts()

        st.dataframe(counts, use_container_width=True, hide_index=True)

        total = int(counts["filas"].sum())
        fact_rows = int(counts.loc[counts["tabla"] == "fact_sales", "filas"].iloc[0])
        m1, m2, m3 = st.columns(3)
        m1.metric("Tablas", len(counts))
        m2.metric("Filas totales", f"{total:,}")
        m3.metric("Tabla de hechos", f"{fact_rows:,} filas")

        st.caption(f"Conectado a `{DB_HOST}` · base `{DB_NAME}` · usuario `{DB_USER}`")

        with st.expander("Vista previa: fact_sales (primeras 10 filas)"):
            st.dataframe(sample("fact_sales", 10), use_container_width=True)
        with st.expander("Vista previa: dim_product (primeras 10 filas)"):
            st.dataframe(sample("dim_product", 10), use_container_width=True)

    except ModuleNotFoundError as e:
        st.error(f"Falta una librería: {e}")
        st.code("python -m pip install psycopg2-binary")
    except Exception as e:
        st.error(f"No se pudo consultar Supabase: {e}")
        st.code("Revisa el archivo .env (DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD).")

with col2:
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
2. Consumo / Spark Structured Streaming
3. Delta Lake
4. Dashboard
"""
    )

    st.subheader("Modelo dimensional")
    st.markdown(
        """
- **Hecho:** `FactSales`
- **Dimensiones:** `DimCalendar`, `DimChannel`, `DimProduct`, `DimStores`

Relaciones:
- `FactSales.DateKey → DimCalendar.DateKey`
- `FactSales.channelKey → DimChannel.ChannelKey`
- `FactSales.StoreKey → DimStores.StoreKey`
- `FactSales.ProductKey → DimProduct.ProductKey`
"""
    )
