# Sales Data Engineering

Plataforma de Ingeniería de Datos para extracción, transformación, procesamiento y análisis de ventas para una empresa de **comercio minorista (retail) multicanal** (tiendas físicas, online y catálogo).

## Quiénes somos
Somos un proyecto de datos enfocado en convertir información de ventas dispersa en información confiable para la toma de decisiones. Construimos un pipeline ETL en Python y un dashboard en Streamlit sobre Supabase para que el negocio vea números consistentes por **fecha, tienda, producto y canal**.

## Qué problemas hay (en la vida real)
- **Gerencia y ventas:** “los números no cuadran” entre tiendas y canales porque los datos están en Excel/CSV sueltos.
- **Finanzas/contadores:** el cierre demora por conciliar archivos y aparecen devoluciones o registros inconsistentes.
- **Auditores:** detectan tarde errores o registros sospechosos (duplicados, faltantes, devoluciones mayores a ventas, cantidades negativas) y falta trazabilidad para respaldar cifras.
- **Analistas:** pierden horas limpiando y uniendo archivos manualmente.
- **TI:** procesos manuales, poca repetibilidad y riesgo al manejar credenciales.

## Cómo lo solucionamos
- **Centralización en la nube:** unificamos 5 fuentes (1 tabla de hechos + 4 dimensiones, 2,285,582 filas) en Supabase con un **modelo estrella** e integridad referencial (FK).
- **ETL y calidad de datos:** limpieza/transformación (fechas, tipos, `snake_case`) y **21 validaciones automáticas** (conteos, nulos, duplicados, claves huérfanas y reglas de negocio). Resultado actual: **21/21 checks OK**.
- **Visibilidad para el negocio:** dashboard en Streamlit con KPIs reales por fecha/tienda/producto/canal, vistas previas y estado del pipeline.
- **Control y trazabilidad:** cada registro conserva claves (orden, fecha, tienda, producto, canal), el proceso es repetible/versionado en GitHub y el acceso usa login con credenciales protegidas en `.env`.
- **Base para escalar:** arquitectura preparada para crecer a Batch/Streaming tipo Medallion (Redpanda, Databricks/Spark, Delta Lake, Docker y Azure planificados).

## Objetivo
Construir una arquitectura de datos que integre procesos Batch y Streaming, utilizando Python, SQL Server, Redpanda Cloud, Databricks y Azure.

## Arquitectura
- **Batch:** CSV/SQL Server -> ETL (Python/Pandas) -> Delta Lake (Bronze/Silver/Gold) -> Dashboard (Streamlit)
- **Streaming:** Evento de venta -> Redpanda (Kafka API) -> Consumo -> Delta Lake -> Dashboard

## Modelo de datos
- Hecho: `FactSales` (OrderID, DateKey, channelKey, StoreKey, ProductKey, SalesQuantity, ReturnQuantity)
- Dimensiones: `DimCalendar`, `DimChannel`, `DimProduct`, `DimStores`

## Estructura
- `app.py` - Dashboard Streamlit (dark premium, Supabase; redirige a `login.py` si no hay sesión)
- `login.py` - Página de login premium glassmorphism (RGB teal, animación fadeUp)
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
python -m streamlit run login.py --server.address 0.0.0.0 --server.port 8501 # Login -> Dashboard
# Usuario: admin / Contraseña: admin123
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
