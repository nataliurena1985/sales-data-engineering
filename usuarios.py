"""Gestión simple de usuarios para el dashboard (demo/local)."""
from __future__ import annotations
import os


def obtener_usuarios() -> dict[str, str]:
    """Devuelve {usuario: password}.

    Demo/local: se lee de variables de entorno. En producción usar BD/secret manager.
    """
    user = os.getenv("APP_USER", "admin")
    password = os.getenv("APP_PASSWORD", "admin123")
    return {user: password}


def validar_usuario(usuario: str, password: str) -> bool:
    usuarios = obtener_usuarios()
    return bool(usuario) and usuarios.get(usuario) == password
