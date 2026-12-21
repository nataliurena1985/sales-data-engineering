"""Conexión y consultas a Supabase (Postgres) para el dashboard."""
from __future__ import annotations

from functools import lru_cache

import pandas as pd
from sqlalchemy import create_engine, text

from src.config import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD


TABLES = ("dim_calendar", "dim_channel", "dim_product", "dim_stores", "fact_sales")


@lru_cache(maxsize=1)
def get_engine():
    if not DB_PASSWORD:
        raise RuntimeError("DB_PASSWORD no configurado. Revisa el archivo .env")
    url = (
        f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}"
        f"@{DB_HOST}:{DB_PORT}/{DB_NAME}?sslmode=require"
    )
    return create_engine(url, pool_pre_ping=True)


def query(sql: str, params: dict | None = None) -> pd.DataFrame:
    with get_engine().connect() as conn:
        return pd.read_sql(text(sql), conn, params=params or {})


def query_one(sql: str, params: dict | None = None):
    with get_engine().connect() as conn:
        return conn.execute(text(sql), params or {}).scalar_one_or_none()


def row_counts() -> pd.DataFrame:
    parts = " UNION ALL ".join(
        f"SELECT '{t}' AS tabla, COUNT(*) AS filas FROM public.{t}" for t in TABLES
    )
    return query(parts + " ORDER BY tabla")


def sample(tabla: str, limit: int = 10) -> pd.DataFrame:
    if tabla not in TABLES:
        raise ValueError(f"Tabla no permitida: {tabla}")
    return query(f"SELECT * FROM public.{tabla} LIMIT {int(limit)}")
