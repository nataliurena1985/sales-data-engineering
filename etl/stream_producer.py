"""Productor de eventos de ventas para Redpanda/Kafka.

Uso:
  python etl/stream_producer.py --count 20 --interval 2
  python etl/stream_producer.py --count 0 --interval 2   # infinito (Ctrl+C para parar)

Requiere en .env:
  REDPANDA_BROKERS=...
  REDPANDA_USER=...
  REDPANDA_PASSWORD=...
  REDPANDA_TOPIC=ventas_stream
  REDPANDA_SASL_MECHANISM=SCRAM-SHA-256
  REDPANDA_SECURITY_PROTOCOL=SASL_SSL
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _import_kafka_producer():
    root_str = str(ROOT)
    removed: list[tuple[int, str]] = []
    for i in range(len(sys.path) - 1, -1, -1):
        pth = sys.path[i]
        if pth in ("", ".", root_str):
            removed.append((i, pth))
            sys.path.pop(i)
    saved = {name: mod for name, mod in list(sys.modules.items()) if name == "kafka" or name.startswith("kafka.")}
    for name in saved:
        del sys.modules[name]
    try:
        from kafka import KafkaProducer  # type: ignore
        return KafkaProducer, None
    except Exception as exc:
        for name, mod in saved.items():
            sys.modules[name] = mod
        return None, exc
    finally:
        for i, pth in sorted(removed):
            sys.path.insert(i, pth)


PRODUCTOS = [
    ("Laptop", 1200.50),
    ("Mouse", 25.00),
    ("Teclado", 45.00),
    ("Monitor", 220.00),
    ("Auriculares", 75.00),
    ("Silla", 180.00),
    ("Webcam", 60.00),
    ("Tablet", 350.00),
]
TIENDAS = ["Madrid", "Bogota", "Lima", "CDMX", "Santiago", "Miami"]


def make_event(seq: int) -> dict:
    producto, precio = random.choice(PRODUCTOS)
    cantidad = random.randint(1, 5)
    return {
        "order_id": 900000 + seq,
        "producto": producto,
        "tienda": random.choice(TIENDAS),
        "cantidad": cantidad,
        "precio": precio,
        "monto": round(precio * cantidad, 2),
        "timestamp": datetime.now(timezone.utc).astimezone().isoformat(),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=30, help="Cantidad de eventos (0 = infinito)")
    parser.add_argument("--interval", type=float, default=2.0, help="Segundos entre eventos")
    parser.add_argument("--topic", default=os.getenv("REDPANDA_TOPIC", "ventas_stream"))
    args = parser.parse_args()

    KafkaProducer, err = _import_kafka_producer()
    if KafkaProducer is None:
        print(f"ERROR: no se pudo importar kafka-python: {err}")
        return 1

    brokers = os.getenv("REDPANDA_BROKERS", "").strip()
    user = os.getenv("REDPANDA_USER", "").strip()
    password = os.getenv("REDPANDA_PASSWORD", "").strip()
    if not brokers or not user or not password:
        print("ERROR: faltan REDPANDA_BROKERS / REDPANDA_USER / REDPANDA_PASSWORD en .env")
        return 1

    producer = KafkaProducer(
        bootstrap_servers=[b.strip() for b in brokers.split(",") if b.strip()],
        security_protocol=os.getenv("REDPANDA_SECURITY_PROTOCOL", "SASL_SSL"),
        sasl_mechanism=os.getenv("REDPANDA_SASL_MECHANISM", "SCRAM-SHA-256"),
        sasl_plain_username=user,
        sasl_plain_password=password,
        linger_ms=0,
    )

    topic = args.topic.strip() or "ventas_stream"
    total = args.count
    print(f"Produciendo eventos a topic='{topic}' (count={total or 'infinito'}, interval={args.interval}s)")
    print("Ctrl+C para detener.\n")

    i = 0
    try:
        while total == 0 or i < total:
            event = make_event(i)
            future = producer.send(topic, value=json.dumps(event).encode("utf-8"))
            future.get(timeout=15)
            print(f"[{i+1}] {event['producto']} | {event['tienda']} | cant={event['cantidad']} | monto={event['monto']} | ts={event['timestamp']}")
            i += 1
            if total == 0 or i < total:
                time.sleep(max(args.interval, 0.1))
    except KeyboardInterrupt:
        print("\nDetenido por el usuario.")
    finally:
        producer.flush(timeout=10)
        producer.close(timeout=10)

    print(f"\nListo: {i} evento(s) enviados a '{topic}'.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
