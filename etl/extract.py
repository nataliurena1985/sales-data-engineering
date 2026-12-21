"""Extracción: lectura de los archivos CSV fuente."""
from __future__ import annotations

from pathlib import Path
import pandas as pd

from src.config import BASE_DATOS_DIR


FILES = {
    "calendar": "DimCalendar.csv",
    "channel": "DimChannel.csv",
    "product": "DimProduct.csv",
    "stores": "DimStores.csv",
    "sales": "FactSales.csv",
}


def _resolve(name: str, source_dir: Path | None = None) -> Path:
    source_dir = Path(source_dir) if source_dir else BASE_DATOS_DIR
    path = source_dir / FILES[name]
    if not path.exists():
        raise FileNotFoundError(f"No se encontró el archivo: {path}")
    return path


def extract_calendar(source_dir: Path | None = None) -> pd.DataFrame:
    return pd.read_csv(_resolve("calendar", source_dir))


def extract_channel(source_dir: Path | None = None) -> pd.DataFrame:
    return pd.read_csv(_resolve("channel", source_dir))


def extract_product(source_dir: Path | None = None) -> pd.DataFrame:
    return pd.read_csv(_resolve("product", source_dir))


def extract_stores(source_dir: Path | None = None) -> pd.DataFrame:
    return pd.read_csv(_resolve("stores", source_dir))


def extract_sales(source_dir: Path | None = None) -> pd.DataFrame:
    return pd.read_csv(_resolve("sales", source_dir))


def extract_all(source_dir: Path | None = None) -> dict[str, pd.DataFrame]:
    """Extrae los 5 CSV y devuelve un dict con los DataFrames."""
    return {
        "calendar": extract_calendar(source_dir),
        "channel": extract_channel(source_dir),
        "product": extract_product(source_dir),
        "stores": extract_stores(source_dir),
        "sales": extract_sales(source_dir),
    }


if __name__ == "__main__":
    dfs = extract_all()
    print("=== EXTRACCION (paso 1) ===")
    for name, df in dfs.items():
        print(f"{name:10s} -> filas={len(df):>10,}  columnas={len(df.columns):>2}  cols={list(df.columns)}")
