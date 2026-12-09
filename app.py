"""Web app de ventas 1C: dashboard y predicción con el API.

Ejecutar con::

    streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from components.menu import menu_lateral
from core.config import API_URL, TITULO_APP
from views import dashboard, prediccion

st.set_page_config(page_title=TITULO_APP, page_icon=":material/storefront:",
                   layout="wide")

VISTAS = {"dashboard": dashboard.mostrar, "prediccion": prediccion.mostrar}

vista = menu_lateral()
with st.sidebar:
    st.divider()
    st.caption(f"API: `{API_URL}`")
VISTAS[vista]()
