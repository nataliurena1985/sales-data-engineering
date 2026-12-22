"""Autenticación básica para Streamlit."""
from __future__ import annotations
import streamlit as st
from usuarios import validar_usuario


def login_requerido() -> bool:
    """Muestra login si no hay sesión. Devuelve True cuando el usuario está autenticado."""
    if st.session_state.get("autenticado"):
        with st.sidebar:
            st.caption(f"Sesión: {st.session_state.get('usuario', '')}")
            if st.button("Cerrar sesión", key="logout_sidebar", use_container_width=True):
                st.session_state.clear()
                st.rerun()
        return True

    st.markdown("### Iniciar sesión")
    st.caption("Acceso al dashboard de Sales Data Engineering.")
    with st.form("login_form", clear_on_submit=False):
        usuario = st.text_input("Usuario")
        password = st.text_input("Contraseña", type="password")
        enviar = st.form_submit_button("Entrar", use_container_width=True)

    if enviar:
        if validar_usuario(usuario.strip(), password):
            st.session_state["autenticado"] = True
            st.session_state["usuario"] = usuario.strip()
            st.rerun()
        else:
            st.error("Usuario o contraseña incorrectos.")

    st.info("Demo: usuario `admin` / contraseña `admin123` (o configura APP_USER/APP_PASSWORD en .env).")
    return False
