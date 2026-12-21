import streamlit as st
from auth import login_requerido

st.set_page_config(
    page_title="Sales Data Engineering",
    page_icon="📊",
    layout="wide",
)

# --- Autenticación ---
if not login_requerido():
    st.stop()

# --- Portada ---
st.markdown(
    """
    <style>
    .hero {
        padding: 1.2rem 1.4rem;
        border-radius: 14px;
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #0b3b2e 100%);
        color: #f8fafc;
        margin-bottom: 1rem;
        border: 1px solid #334155;
    }
    .hero h1 { margin: 0 0 0.25rem 0; font-size: 2rem; }
    .hero p  { margin: 0.15rem 0; color: #cbd5e1; }
    .badge {
        display: inline-block; padding: 0.2rem 0.6rem; margin-right: 0.35rem;
        border-radius: 999px; background: #134e4a; color: #ccfbf1; font-size: 0.8rem;
    }
    </style>
    <div class="hero">
        <h1>📊 Sales Data Engineering</h1>
        <p>Plataforma de ingeniería de datos para extracción, transformación, procesamiento y análisis de ventas.</p>
        <p>
            <span class="badge">Python</span>
            <span class="badge">ETL / ELT</span>
            <span class="badge">SQL Server / Supabase</span>
            <span class="badge">Redpanda</span>
            <span class="badge">Databricks</span>
            <span class="badge">Delta Lake</span>
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.caption("Proyecto paso a paso: extracción → transformación → carga → análisis. Arquitectura Medallion (Bronze/Silver/Gold).")

# --- Sidebar ---
with st.sidebar:
    st.header("Sales Data Engineering")
    st.write("**Flujos:** Batch + Streaming")
    st.write("**Fuentes:** Supabase (1 hecho + 4 dimensiones)")
    st.divider()
    st.write("**Estado del proyecto**")
    st.success("Paso 1: Extracción ✅")
    st.info("Paso 2: Transformación ⏳")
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
