"""Transformación: normalización de datos desde Supabase.

Este módulo toma los datos ya cargados en la nube y los deja en un formato
consistente para análisis:

- nombres de columnas en snake_case
- fechas como datetime
- claves como enteros
- textos sin espacios extra y cadenas vacías convertidas en nulo
- cantidades y precios como tipos numéricos
"""
from __future__ import annotations

import pandas as pd

from src.supabase_db import query


# -------------------------- helpers --------------------------
def _to_date(df: pd.DataFrame, col: str) -> pd.DataFrame:
    df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


def _to_int(df: pd.DataFrame, cols: str | list[str]) -> pd.DataFrame:
    cols = [cols] if isinstance(cols, str) else cols
    for col in cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
    return df


def _to_float(df: pd.DataFrame, cols: str | list[str]) -> pd.DataFrame:
    cols = [cols] if isinstance(cols, str) else cols
    for col in cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Float64")
    return df


def _to_text(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    for col in cols:
        df[col] = (
            df[col]
            .astype("string")
            .str.strip()
            .replace({"": pd.NA})
        )
    return df


# -------------------------- dimensiones --------------------------
def transform_calendar() -> pd.DataFrame:
    df = query("SELECT date_key FROM public.dim_calendar ORDER BY date_key")
    return _to_date(df.copy(), "date_key")


def transform_channel() -> pd.DataFrame:
    df = query("SELECT channel_key, channel_name FROM public.dim_channel ORDER BY channel_key")
    df = df.copy()
    df = _to_int(df, "channel_key")
    return _to_text(df, ["channel_name"])


def transform_product() -> pd.DataFrame:
    df = query(
        """
        SELECT product_key, product_description, manufacturer, brand_name,
               class_name, color_name, size, unit_cost, unit_price,
               product_subcategory_name, product_category
        FROM public.dim_product
        ORDER BY product_key
        """
    )
    df = df.copy()
    df = _to_int(df, "product_key")
    df = _to_float(df, ["unit_cost", "unit_price"])
    df = _to_text(
        df,
        [
            "product_description",
            "manufacturer",
            "brand_name",
            "class_name",
            "color_name",
            "size",
            "product_subcategory_name",
            "product_category",
        ],
    )
    return df


def transform_stores() -> pd.DataFrame:
    df = query(
        """
        SELECT store_key, store_type, store_name, continent_name, region_country_name
        FROM public.dim_stores
        ORDER BY store_key
        """
    )
    df = df.copy()
    df = _to_int(df, "store_key")
    return _to_text(
        df,
        ["store_type", "store_name", "continent_name", "region_country_name"],
    )


# -------------------------- hechos --------------------------
def transform_fact(limit: int | None = None) -> pd.DataFrame:
    """Transforma fact_sales. Por defecto trae todo (~2.28M filas).

    Para pruebas rápidas usar limit=1000.
    """
    sql = """
        SELECT order_id, date_key, channel_key, store_key, product_key,
               sales_quantity, return_quantity
        FROM public.fact_sales
        ORDER BY date_key, order_id
    """
    if limit is not None:
        sql += f" LIMIT {int(limit)}"

    df = query(sql).copy()
    df = _to_int(df, ["order_id", "channel_key", "store_key", "product_key"])
    df = _to_date(df, "date_key")
    df = _to_int(df, ["sales_quantity", "return_quantity"])
    return df


def transform_all(limit_fact: int | None = 1000) -> dict[str, pd.DataFrame]:
    """Transforma dimensiones completas y una muestra de la tabla de hechos."""
    return {
        "calendar": transform_calendar(),
        "channel": transform_channel(),
        "product": transform_product(),
        "stores": transform_stores(),
        "sales": transform_fact(limit=limit_fact),
    }


if __name__ == "__main__":
    dfs = transform_all(limit_fact=1000)
    print("=== TRANSFORMACION (paso 2) ===")
    for name, df in dfs.items():
        print(f"\n[{name}] filas={len(df):,} columnas={len(df.columns)}")
        print(df.dtypes.to_string())
        print(df.head(3).to_string(index=False))
