from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
# Los CSV originales están en BaseDatos/ (los usamos como raw)
BASE_DATOS_DIR = BASE_DIR / "BaseDatos"

# Base de datos (Supabase/Postgres)
DB_HOST = os.getenv("DB_HOST", "aws-1-us-east-2.pooler.supabase.com")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "postgres")
DB_USER = os.getenv("DB_USER", "postgres.aqwsdvphfgftmbhezsex")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")

# SQL Server
SQLSERVER_HOST = os.getenv("SQLSERVER_HOST", "localhost")
SQLSERVER_DB = os.getenv("SQLSERVER_DB", "SalesDW")
SQLSERVER_USER = os.getenv("SQLSERVER_USER", "sa")
SQLSERVER_PASSWORD = os.getenv("SQLSERVER_PASSWORD", "")

# Redpanda
REDPANDA_BROKERS = os.getenv("REDPANDA_BROKERS", "")
REDPANDA_USER = os.getenv("REDPANDA_USER", "")
REDPANDA_PASSWORD = os.getenv("REDPANDA_PASSWORD", "")
REDPANDA_TOPIC = os.getenv("REDPANDA_TOPIC", "ventas_stream")
