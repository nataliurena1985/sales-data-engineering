"""
Login premium glassmorphism - Sales Data Engineering.
Ejecutar:
    streamlit run login.py

CSS embebido (sin librerías UI externas). Valida contra APP_USER/APP_PASSWORD
(fallback admin/admin123) usando usuarios.validar_usuario.
"""
from __future__ import annotations

import os

import streamlit as st

from usuarios import validar_usuario

st.set_page_config(
    page_title="Login | Sales Data Engineering",
    page_icon="▲",
    layout="wide",
)

APP_USER = os.getenv("APP_USER", "admin")
APP_PASSWORD = os.getenv("APP_PASSWORD", "admin123")


# -----------------------------------------------------------------------------
# CSS
# -----------------------------------------------------------------------------
def inject_css() -> None:
    st.markdown(
        """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
  --bg-primary: #0a0f1a;
  --bg-card: rgba(17,24,39,.72);
  --border-card: rgba(255,255,255,.08);
  --text-primary: #f1f5f9;
  --text-secondary: #94a3b8;
  --accent: #14b8a6;
  --accent-bright: #2dd4bf;
  --error: #ef4444;
  --success: #22c55e;
}

html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }

/* Fondo con glow teal superior derecho */
.stApp {
  background: radial-gradient(700px 400px at 85% -10%, rgba(20,184,166,.18), transparent), var(--bg-primary);
  color: var(--text-primary);
}
[data-testid="stAppViewContainer"] { background: transparent; }
[data-testid="stHeader"] { background: transparent; }

.block-container {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 82vh;
  padding: 2rem 1rem;
  max-width: 720px;
}

/* Tarjeta */
.login-card {
  width: 100%;
  max-width: 420px;
  background: var(--bg-card);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border: 1px solid var(--border-card);
  border-radius: 18px;
  padding: 34px 30px;
  box-shadow: 0 20px 50px rgba(0,0,0,.45);
  animation: fadeUp 0.6s ease both;
}

@keyframes fadeUp {
  from { opacity: 0; transform: translateY(18px); }
  to   { opacity: 1; transform: translateY(0); }
}

/* Header */
.login-brand { display: flex; align-items: center; gap: 10px; }
.login-logo {
  width: 38px;
  height: 38px;
  border-radius: 10px;
  background: rgba(20,184,166,.15);
  color: #2dd4bf;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  font-weight: bold;
  box-shadow: 0 0 0 1px rgba(45,212,191,.22), 0 6px 18px rgba(20,184,166,.18);
}
.login-title {
  font-size: 1.5rem;
  font-weight: 700;
  color: #f1f5f9;
  margin: 0;
  line-height: 1.2;
}
.login-subtitle {
  color: #94a3b8;
  font-size: 0.9rem;
  margin: 10px 0 22px 0;
  line-height: 1.45;
}

/* Labels de Streamlit */
div[data-testid="stTextInput"] label {
  color: #cbd5e1 !important;
  font-weight: 500 !important;
  font-size: 0.85rem !important;
}

/* Inputs nativos de Streamlit */
div[data-testid="stTextInput"] input {
  background: rgba(15,23,42,.8) !important;
  border: 1px solid rgba(255,255,255,.12) !important;
  border-radius: 10px !important;
  padding: 12px 14px !important;
  color: #f1f5f9 !important;
  font-family: 'Inter', sans-serif !important;
  transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
}
div[data-testid="stTextInput"] input::placeholder { color: #64748b !important; }
div[data-testid="stTextInput"] input:focus {
  outline: none !important;
  border-color: #14b8a6 !important;
  box-shadow: 0 0 0 3px rgba(20,184,166,.18) !important;
}
div[data-testid="stTextInput"] input[type="password"] {
  letter-spacing: 0.05rem !important;
}

/* Espacio entre campos */
div[data-testid="stTextInput"] { margin-bottom: 0.7rem !important; }

/* Fila recordarme / olvidaste */
.login-extra {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.82rem;
  color: #94a3b8;
  margin: 2px 0 14px 0;
}
.login-extra a {
  color: #2dd4bf;
  text-decoration: none;
}
.login-extra a:hover { text-decoration: underline; }
.login-check {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
}
.login-check input { accent-color: #14b8a6; }

/* Botón submit */
div[data-testid="stFormSubmitButton"] > button {
  width: 100% !important;
  background: linear-gradient(135deg, #14b8a6, #0d9488) !important;
  color: #042f2a !important;
  font-weight: 700 !important;
  border: none !important;
  border-radius: 10px !important;
  padding: 12px !important;
  margin-top: 6px !important;
  font-family: 'Inter', sans-serif !important;
  transition: transform 0.2s ease, box-shadow 0.2s ease !important;
}
div[data-testid="stFormSubmitButton"] > button:hover {
  transform: translateY(-2px) !important;
  box-shadow: 0 8px 22px rgba(20,184,166,.35) !important;
}

/* Form sin borde extra */
div[data-testid="stForm"] {
  background: transparent !important;
  border: none !important;
  padding: 0 !important;
}

/* Banner demo */
.login-demo {
  background: rgba(20,184,166,.08);
  border: 1px solid rgba(20,184,166,.22);
  border-radius: 10px;
  padding: 10px 14px;
  color: #94a3b8;
  font-size: 0.8rem;
  text-align: center;
  margin-top: 16px;
}
.login-demo code { color: #2dd4bf; font-family: monospace; }

/* Footer */
.login-footer {
  text-align: center;
  color: #475569;
  font-size: 0.75rem;
  margin-top: 18px;
}

/* Mensajes */
div[data-testid="stAlert"] { border-radius: 10px !important; }

/* Responsive */
@media (max-width: 600px) {
  .login-card { width: 90%; padding: 26px 20px; }
  .login-title { font-size: 1.3rem; }
}

#MainMenu {visibility:hidden;}
footer {visibility:hidden;}
</style>
""",
        unsafe_allow_html=True,
    )


# -----------------------------------------------------------------------------
# UI
# -----------------------------------------------------------------------------
def render_card_start() -> None:
    st.markdown(
        """
<div class="login-card">
  <div class="login-brand">
    <div class="login-logo">▲</div>
    <h1 class="login-title">Sales Data Engineering</h1>
  </div>
  <p class="login-subtitle">Acceso al panel de control de tu plataforma de datos.</p>
""",
        unsafe_allow_html=True,
    )


def render_card_end() -> None:
    st.markdown(
        f"""
<div class="login-extra">
  <span class="login-check"><input type="checkbox" /> Recordarme</span>
  <a href="#" onclick="return false;">¿Olvidaste tu contraseña?</a>
</div>
<div class="login-demo">
  🧪 Demo: usuario <code>{APP_USER}</code> / contraseña <code>{APP_PASSWORD}</code>
</div>
<div class="login-footer">© 2026 · Sales Data Engineering</div>
</div>
""",
        unsafe_allow_html=True,
    )


def main() -> None:
    inject_css()

        # Si ya hay sesi?n, mostramos el dashboard aqu? mismo (misma app),
    # evitando st.switch_page (Streamlit no navega a .py sueltos en la ra?z).
    if st.session_state.get("auth"):
        import importlib
        import app as app_module

        importlib.reload(app_module)
        app_module.main()
        st.stop()

    render_card_start()

    with st.form("login_form"):
        usuario = st.text_input("👤 Usuario", placeholder="admin", autocomplete="username")
        password = st.text_input(
            "🔒 Contraseña", placeholder="••••••••", type="password", autocomplete="current-password"
        )
        enviar = st.form_submit_button("Entrar", use_container_width=True)

    if enviar:
        if not usuario.strip() or not password:
            st.error("⚠️ Completa usuario y contraseña.")
        elif validar_usuario(usuario.strip(), password):
            st.session_state["auth"] = True
            st.session_state["autenticado"] = True
            st.session_state["usuario"] = usuario.strip()
            st.success("✅ Sesión iniciada")
            st.rerun()
        else:
            st.error("❌ Credenciales incorrectas.")

    render_card_end()


if __name__ == "__main__":
    main()
