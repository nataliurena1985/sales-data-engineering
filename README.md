# Sales Data Engineering

Plataforma de Ingeniería de Datos para extracción, transformación, procesamiento y análisis de ventas.

## Objetivo
Construir una arquitectura de datos que integre procesos Batch y Streaming, utilizando Python, SQL Server, Redpanda Cloud, Databricks y Azure.

## Arquitectura
- **Batch:** CSV/SQL Server -> ETL (Python/Pandas) -> Delta Lake (Bronze/Silver/Gold) -> Dashboard (Streamlit)
- **Streaming:** Evento de venta -> Redpanda (Kafka API) -> Consumo -> Delta Lake -> Dashboard

## Modelo de datos
- Hecho: `FactSales` (OrderID, DateKey, channelKey, StoreKey, ProductKey, SalesQuantity, ReturnQuantity)
- Dimensiones: `DimCalendar`, `DimChannel`, `DimProduct`, `DimStores`

## Estructura
- `app.py` - Dashboard Streamlit
- `auth.py` / `usuarios.py` - Autenticación básica del dashboard
- `etl/` - Extract, Transform, Validation, Load, Pipeline
- `src/` - Configuración, conexiones y utilidades UI (`src/ui.py`)
- `assets/` - Diseño: `logo.png`, `header.html`, `style.css`, `script.js` (Bootstrap 5 + Bootstrap Icons por CDN)
- `kafka/` - Productor de eventos
- `databricks/` - Notebooks/scripts Bronze/Silver/Gold
- `pages/` - Páginas del dashboard
- `data/` - Datos raw/processed
- `Supabase` - Fuente de datos actual (1 hecho + 4 dimensiones)

## Ejecución (paso a paso)
```powershell
cd C:\Users\Claudia\Desktop\sales_data_v2
python -m streamlit run app.py --server.address 0.0.0.0 --server.port 8501 # Dashboard
# Nota: los datos se consultan desde Supabase (.env), no desde CSV locales.
```

## Pruebas del pipeline
```powershell
python -m etl.extract                 # Extracción CSV (si están disponibles)
python -m etl.transform               # Transformación (muestra de 1,000 filas de hechos)
python -m etl.validation              # Validación en Supabase (21 checks)
```

Resultado actual de validación: **21/21 checks OK** (conteos, nulos, duplicados, FK y reglas de negocio).

## Dashboard (estructura)
- Encabezado HTML con Bootstrap, paleta de colores y glow del cursor.
- Logo local (`assets/logo.png`) + navegación con pestañas: **Dashboard**, **ETL Pipeline**, **Datos**, **Config**.
- KPIs superiores calculados desde Supabase: registros totales, tablas activas, última fecha y errores de calidad.
- Contenido principal en 2 columnas (gráfico de filas + arquitectura).

## Variables de entorno
Copiar `.env.example` a `.env` y completar credenciales.
