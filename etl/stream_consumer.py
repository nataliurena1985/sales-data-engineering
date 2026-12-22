"""Consumer Redpanda -> Supabase (ventas_tiempo_real).

Uso:
    python etl/stream_consumer.py --max 10
    python etl/stream_consumer.py --max 10 --guardar
    python etl/stream_consumer.py --max 10 --guardar --demo   (sin Redpanda, prueba local)

Requiere en .env:
    REDPANDA_BROKERS=...
    REDPANDA_USER=...
    REDPANDA_PASSWORD=...
    REDPANDA_TOPIC=ventas_stream

    DB_HOST/DB_PORT/DB_NAME/DB_USER/DB_PASSWORD (para --guardar)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _import_kafka():
    # Evita colisi?n con la carpeta local ./kafka
    root = str(ROOT)
    removed = []
    for p in ("", ".", root):
        while p in sys.path:
            sys.path.remove(p)
            removed.append(p)
    try:
        from kafka import KafkaConsumer  # type: ignore

        return KafkaConsumer
    finally:
        for p in reversed(removed):
            sys.path.insert(0, p)


def _to_int(value):
    if value is None or value == "":
        return None
    try:
        s = str(value).strip()
        digits = "".join(ch for ch in s if ch.isdigit())
        return int(digits) if digits else int(s)
    except Exception:
        return None


def _to_float(value):
    if value is None or value == "":
        return None
    try:
        return float(value)
    except Exception:
        return None


def main():
    parser = argparse.ArgumentParser(description="Consume ventas_stream y opcionalmente guarda en Supabase")
    parser.add_argument("--max", type=int, default=10, help="Maximo de mensajes a leer")
    parser.add_argument("--guardar", action="store_true", help="Insertar en public.ventas_tiempo_real")
    parser.add_argument("--demo", action="store_true", help="Generar eventos de prueba locales (sin Redpanda)")
    args = parser.parse_args()

    brokers = os.getenv("REDPANDA_BROKERS", "").strip()
    user = os.getenv("REDPANDA_USER", "").strip()
    password = os.getenv("REDPANDA_PASSWORD", "").strip()
    topic = os.getenv("REDPANDA_TOPIC", "ventas_stream").strip() or "ventas_stream"

    # Modo demo: no requiere Redpanda (?til para probar Supabase)
    if args.demo:
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc).isoformat()
        base = [
            ("Laptop", "Madrid", 1, 1200.50),
            ("Mouse", "Bogota", 2, 25.0),
            ("Teclado", "Lima", 1, 45.0),
            ("Monitor", "CDMX", 1, 220.0),
        ]
        demo = []
        for i in range(min(args.max, 50)):
            prod, tienda, cant, precio = base[i % len(base)]
            demo.append(
                {
                    "order_id": 900000 + i,
                    "producto": prod,
                    "tienda": tienda,
                    "cantidad": cant,
                    "precio": precio,
                    "monto": cant * precio,
                    "timestamp": now,
                }
            )

        engine = None
        if args.guardar:
            sys.path.insert(0, str(ROOT))
            from src.supabase_db import get_engine

            engine = get_engine()

        guardados = 0
        for i, row in enumerate(demo, 1):
            print(f"[{i}] {row['producto']} | {row['tienda']} | cant={row['cantidad']} | monto={row['monto']}")
            if engine is not None:
                from sqlalchemy import text

                with engine.begin() as conn:
                    conn.execute(
                        text(
                            """
                            INSERT INTO public.ventas_tiempo_real
                            (order_id, producto, tienda, cantidad, precio, monto, timestamp)
                            VALUES (:order_id,:producto,:tienda,:cantidad,:precio,:monto,:timestamp)
                            """
                        ),
                        row,
                    )
                guardados += 1
                print("     -> guardado en Supabase")
        print(f"Listo (DEMO). Leidos={len(demo)} Guardados={guardados}")
        return

    if not brokers or not user or not password:
        print("ERROR: faltan REDPANDA_BROKERS / REDPANDA_USER / REDPANDA_PASSWORD en .env")
        sys.exit(1)

    if "seed-xxxx" in brokers or user == "tu_usuario" or password == "tu_password":
        print("ERROR: REDPANDA_* en .env tiene valores de ejemplo (no son reales).")
        print("Para conectar a Redpanda Cloud debes poner tus credenciales reales:")
        print("  REDPANDA_BROKERS=seed-<tu-cluster>.cloud.redpanda.com:9092")
        print("  REDPANDA_USER=<tu_usuario_real>")
        print("  REDPANDA_PASSWORD=<tu_password_real>")
        print()
        print("Si NO tienes Redpanda todav?a, prueba el flujo local con:")
        print("  python etl/stream_consumer.py --max 10 --guardar --demo")
        sys.exit(1)

    try:
        KafkaConsumer = _import_kafka()
    except Exception:
        print("ERROR: falta kafka-python. Instala con: python -m pip install kafka-python")
        sys.exit(1)

    try:
        consumer = KafkaConsumer(
            topic,
            bootstrap_servers=[b.strip() for b in brokers.split(",") if b.strip()],
            security_protocol=os.getenv("REDPANDA_SECURITY_PROTOCOL", "SASL_SSL"),
            sasl_mechanism=os.getenv("REDPANDA_SASL_MECHANISM", "SCRAM-SHA-256"),
            sasl_plain_username=user,
            sasl_plain_password=password,
            auto_offset_reset="latest",
            enable_auto_commit=True,
            consumer_timeout_ms=5000,
            value_deserializer=lambda v: v,
            group_id=f"etl-consumer-{os.getpid()}",
        )
    except Exception as e:
        print(f"ERROR: no se pudo conectar a Redpanda ({type(e).__name__}).")
        print(f"Detalle: {e}")
        print("Verifica REDPANDA_BROKERS/USER/PASSWORD en .env y que el cluster est? activo.")
        sys.exit(1)

    engine = None
    if args.guardar:
        sys.path.insert(0, str(ROOT))
        from src.supabase_db import get_engine

        engine = get_engine()

    print(f"Escuchando topic='{topic}' (max={args.max}, guardar={args.guardar})...")
    leidos = 0
    guardados = 0

    for msg in consumer:
        try:
            payload = msg.value
            if isinstance(payload, (bytes, bytearray)):
                payload = payload.decode("utf-8", errors="replace")
            data = json.loads(payload)
        except Exception as e:
            print(f"[saltado] mensaje inv?lido: {e}")
            continue

        leidos += 1
        precio = _to_float(data.get("precio"))
        cantidad = _to_int(data.get("cantidad"))
        monto = _to_float(data.get("monto"))
        if monto is None and precio is not None and cantidad is not None:
            monto = precio * cantidad

        row = {
            "order_id": _to_int(data.get("id") or data.get("order_id")),
            "producto": data.get("producto"),
            "tienda": data.get("tienda"),
            "cantidad": cantidad,
            "precio": precio,
            "monto": monto,
            "timestamp": str(data.get("timestamp")) if data.get("timestamp") is not None else None,
        }
        print(
            f"[{leidos}] {row['producto']} | {row['tienda']} | cant={row['cantidad']} | monto={row['monto']}"
        )

        if engine is not None:
            from sqlalchemy import text

            with engine.begin() as conn:
                conn.execute(
                    text(
                        """
                        INSERT INTO public.ventas_tiempo_real
                        (order_id, producto, tienda, cantidad, precio, monto, timestamp)
                        VALUES (:order_id, :producto, :tienda, :cantidad, :precio, :monto, :timestamp)
                        """
                    ),
                    row,
                )
            guardados += 1
            print("     -> guardado en Supabase")

        if leidos >= args.max:
            break

    try:
        consumer.close()
    except Exception:
        pass

    print(f"Listo. Leidos={leidos} Guardados={guardados}")
    if leidos == 0:
        print("No llegaron mensajes. Verifica que el producer est? enviando al topic.")


if __name__ == "__main__":
    main()
