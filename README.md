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

## Arquitectura del proyecto
La arquitectura contempla dos flujos principales de procesamiento:

### Diagrama en bloques (flujo implementado)

![Arquitectura del proyecto - Sales Data Engineering](assets/arquitectura.svg)

- **Batch:** CSV -> ETL (Python/Pandas) -> Supabase (modelo estrella) -> Dashboard (Streamlit)
- **Streaming:** Producer (evento de venta) -> Redpanda (Kafka API, topic `ventas_stream`) -> Dashboard en vivo / Consumer -> Supabase (`ventas_tiempo_real`)

## Modelo de datos
- Hecho: `FactSales` (OrderID, DateKey, channelKey, StoreKey, ProductKey, SalesQuantity, ReturnQuantity)
- Dimensiones: `DimCalendar`, `DimChannel`, `DimProduct`, `DimStores`

## Estructura
- `app.py` - Dashboard Streamlit (dark premium, Supabase; redirige a `login.py` si no hay sesión)
- `login.py` - Página de login premium glassmorphism (RGB teal, animación fadeUp)
- `auth.py` / `usuarios.py` - Autenticación básica del dashboard
- `etl/` - Extract, Transform, Validation, Load, Pipeline, Streaming (`stream_producer.py`, `stream_consumer.py`)
- `src/` - Configuración, conexiones y utilidades UI (`src/ui.py`)
- `assets/` - Diseño e imágenes: `logo.png`, `header.html`, `style.css`, `script.js`, `star_schema.svg`, `arquitectura.svg`
- `kafka/` - Productor de eventos
- `databricks/` - Notebooks/scripts Bronze/Silver/Gold
- `pages/` - Páginas del dashboard (`3_Streaming_Health.py`)
- `data/` - Datos raw/processed
- `Supabase` - Fuente de datos actual (1 hecho + 4 dimensiones + `ventas_tiempo_real`)

## Ejecución (paso a paso)
```powershell
cd C:\Users\Claudia\Desktop\sales_data_v2
streamlit run app.py
# Alternativa (con login): python -m streamlit run login.py --server.address 0.0.0.0 --server.port 8501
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

## Streaming en tiempo real (Redpanda)

Redpanda es una plataforma de streaming compatible con la **API de Kafka** (usa el mismo protocolo que Kafka, pero más liviana de operar). En este proyecto se usa para simular/recibir **eventos de ventas en tiempo real**.

### Cómo funciona en este proyecto
1. **Producer** (`etl/stream_producer.py`) genera eventos de venta (JSON) y los publica en el topic `ventas_stream` de Redpanda.
2. **Redpanda** recibe y almacena los eventos en el topic (cola/stream).
3. **Dashboard** (`pages/3_Streaming_Health.py`) se conecta a Redpanda y muestra en vivo la última venta, latencia aproximada, throughput y una tabla de los últimos eventos.
4. **Consumer** (`etl/stream_consumer.py`) lee eventos del topic y (opcional) los guarda en Supabase en la tabla `public.ventas_tiempo_real`.

> Importante: `3_Streaming_Health` muestra datos **en vivo** desde Redpanda (requiere producer enviando mensajes). El comando `--demo` del consumer guarda datos de prueba en Supabase sin necesidad de Redpanda.

### Variables `.env` (Redpanda)
```env
REDPANDA_BROKERS=<bootstrap-server>:9092
REDPANDA_USER=<usuario>
REDPANDA_PASSWORD=<password>
REDPANDA_TOPIC=ventas_stream
REDPANDA_SASL_MECHANISM=SCRAM-SHA-256
REDPANDA_SECURITY_PROTOCOL=SASL_SSL
```

### Comandos
```powershell
# 1) Levantar el dashboard
python -m streamlit run login.py --server.address 0.0.0.0 --server.port 8501
# Login: admin / admin123 -> abrir la página "3_Streaming_Health"

# 2) Enviar eventos de prueba a Redpanda (producer, en otra terminal)
python etl/stream_producer.py --count 0 --interval 2   # 0 = infinito, Ctrl+C para parar

# 3) Consumir eventos de Redpanda y guardarlos en Supabase (opcional)
python etl/stream_consumer.py --max 10 --guardar

# 4) Prueba local SIN Redpanda (genera e inserta en ventas_tiempo_real)
python etl/stream_consumer.py --max 10 --guardar --demo
```

## Diagrama ER (Star Schema)

Diagrama del modelo estrella (Data Warehouse de ventas retail / Contoso). La tabla de hechos **FactVentas** queda al centro conectada 1:N con sus dimensiones.

![Diagrama Estrella - Sales Data](assets/star_schema.svg)

### Tablas y campos (referencia)

- **FactVentas** (hechos, centro): `SaleKey (PK)`, `DateKey (FK)`, `ChannelKey (FK)`, `ProductKey (FK)`, `StoreKey (FK)`, `Quantity`, `TotalAmount`.
- **DimCalendar** (cuándo): `DateKey (PK)`.
- **DimChannel** (cómo): `ChannelKey (PK)`, `ChannelName`.
- **DimProduct** (qué): `ProductKey (PK)`, `ProductDescription`, `Manufacturer`, `BrandName`, `Classlase`, `ColorName`, `Size`, `UnitPrice`, `UnitCost`, `ProductSubcategoryName`, `ProductCategory`.
- **DimStores** (dónde): `StoreKey (PK)`, `StoreType`, `StoreName`, `ContinentName`, `RegionCountryName`.

Relaciones: **1:N** desde cada dimensión hacia `FactVentas` (una fila de dimensión se relaciona con muchas ventas).

## Variables de entorno
Copiar `.env.example` a `.env` y completar credenciales.
