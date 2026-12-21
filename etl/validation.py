"""Validación de calidad de datos sobre Supabase.

Las comprobaciones se ejecutan en el servidor (SQL) para no descargar
la tabla de hechos completa (2.28M filas) al cliente.
"""
from __future__ import annotations

import pandas as pd

from src.supabase_db import query, query_one


ESPERADOS = {
    "dim_calendar": 1096,
    "dim_channel": 4,
    "dim_product": 1690,
    "dim_stores": 310,
    "fact_sales": 2282482,
}

FK_CHECKS = {
    "fk_fecha": """
        SELECT COUNT(*) FROM public.fact_sales f
        LEFT JOIN public.dim_calendar d ON d.date_key = f.date_key
        WHERE d.date_key IS NULL
    """,
    "fk_canal": """
        SELECT COUNT(*) FROM public.fact_sales f
        LEFT JOIN public.dim_channel d ON d.channel_key = f.channel_key
        WHERE d.channel_key IS NULL
    """,
    "fk_tienda": """
        SELECT COUNT(*) FROM public.fact_sales f
        LEFT JOIN public.dim_stores d ON d.store_key = f.store_key
        WHERE d.store_key IS NULL
    """,
    "fk_producto": """
        SELECT COUNT(*) FROM public.fact_sales f
        LEFT JOIN public.dim_product d ON d.product_key = f.product_key
        WHERE d.product_key IS NULL
    """,
}


def check_row_counts() -> pd.DataFrame:
    actual = query(
        " UNION ALL ".join(
            f"SELECT '{t}' AS tabla, COUNT(*) AS filas FROM public.{t}"
            for t in ESPERADOS
        )
    ).set_index("tabla")["filas"]

    rows = []
    for tabla, esperado in ESPERADOS.items():
        valor = int(actual.get(tabla, 0))
        rows.append(
            {
                "check": f"filas_{tabla}",
                "estado": "OK" if valor == esperado else "ERROR",
                "detalle": f"esperado={esperado:,} actual={valor:,}",
            }
        )
    return pd.DataFrame(rows)


def check_nulls() -> pd.DataFrame:
    sqls = {
        "nulos_fact_sales": """
            SELECT COUNT(*) FROM public.fact_sales
            WHERE order_id IS NULL OR date_key IS NULL OR channel_key IS NULL
               OR store_key IS NULL OR product_key IS NULL
               OR sales_quantity IS NULL OR return_quantity IS NULL
        """,
        "nulos_dim_channel": """
            SELECT COUNT(*) FROM public.dim_channel
            WHERE channel_key IS NULL OR channel_name IS NULL OR BTRIM(channel_name) = ''
        """,
        "nulos_dim_product": """
            SELECT COUNT(*) FROM public.dim_product
            WHERE product_key IS NULL OR BTRIM(product_description) = ''
               OR BTRIM(brand_name) = '' OR unit_cost IS NULL OR unit_price IS NULL
        """,
        "nulos_dim_stores": """
            SELECT COUNT(*) FROM public.dim_stores
            WHERE store_key IS NULL OR BTRIM(store_name) = ''
               OR BTRIM(region_country_name) = ''
        """,
    }
    return pd.DataFrame(
        [
            {
                "check": name,
                "estado": "OK" if (v := int(query_one(sql))) == 0 else "ERROR",
                "detalle": f"{v:,} filas con nulos/vacíos",
            }
            for name, sql in sqls.items()
        ]
    )


def check_duplicates() -> pd.DataFrame:
    sqls = {
        "dup_dim_calendar": "SELECT COUNT(*) FROM (SELECT date_key FROM public.dim_calendar GROUP BY date_key HAVING COUNT(*) > 1) t",
        "dup_dim_channel": "SELECT COUNT(*) FROM (SELECT channel_key FROM public.dim_channel GROUP BY channel_key HAVING COUNT(*) > 1) t",
        "dup_dim_product": "SELECT COUNT(*) FROM (SELECT product_key FROM public.dim_product GROUP BY product_key HAVING COUNT(*) > 1) t",
        "dup_dim_stores": "SELECT COUNT(*) FROM (SELECT store_key FROM public.dim_stores GROUP BY store_key HAVING COUNT(*) > 1) t",
        "dup_fact_linea": """
            SELECT COUNT(*) FROM (
                SELECT order_id, date_key, channel_key, store_key, product_key
                FROM public.fact_sales
                GROUP BY order_id, date_key, channel_key, store_key, product_key
                HAVING COUNT(*) > 1
            ) t
        """,
    }
    return pd.DataFrame(
        [
            {
                "check": name,
                "estado": "OK" if (v := int(query_one(sql))) == 0 else "ERROR",
                "detalle": f"{v:,} claves duplicadas",
            }
            for name, sql in sqls.items()
        ]
    )


def check_foreign_keys() -> pd.DataFrame:
    rows = []
    for name, sql in FK_CHECKS.items():
        v = int(query_one(sql))
        rows.append(
            {
                "check": name,
                "estado": "OK" if v == 0 else "ERROR",
                "detalle": f"{v:,} registros huérfanos",
            }
        )
    return pd.DataFrame(rows)


def check_business_rules() -> pd.DataFrame:
    sqls = {
        "cantidades_negativas": """
            SELECT COUNT(*) FROM public.fact_sales
            WHERE sales_quantity < 0 OR return_quantity < 0
        """,
        "devolucion_mayor_venta": """
            SELECT COUNT(*) FROM public.fact_sales
            WHERE return_quantity > sales_quantity
        """,
        "fecha_fuera_calendario": """
            SELECT COUNT(*) FROM public.fact_sales
            WHERE date_key < (SELECT MIN(date_key) FROM public.dim_calendar)
               OR date_key > (SELECT MAX(date_key) FROM public.dim_calendar)
        """,
    }
    return pd.DataFrame(
        [
            {
                "check": name,
                "estado": "OK" if (v := int(query_one(sql))) == 0 else "ERROR",
                "detalle": f"{v:,} registros inconsistentes",
            }
            for name, sql in sqls.items()
        ]
    )


def ejecutar_validacion() -> pd.DataFrame:
    reporte = pd.concat(
        [
            check_row_counts(),
            check_nulls(),
            check_duplicates(),
            check_foreign_keys(),
            check_business_rules(),
        ],
        ignore_index=True,
    )
    return reporte


if __name__ == "__main__":
    print("=== VALIDACION (paso 2) ===")
    reporte = ejecutar_validacion()
    print(reporte.to_string(index=False))
    print(f"\nResultado: {(reporte['estado'] == 'OK').sum()}/{len(reporte)} checks OK")
