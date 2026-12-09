"""Menú de la barra lateral con tarjetas (ícono, nombre y frase)."""

from __future__ import annotations

import streamlit as st

from core.config import MENU, TITULO_APP


def menu_lateral() -> str:
    """Dibuja el menú y devuelve la vista activa.

    Returns:
        Llave de la vista seleccionada (``dashboard`` o ``prediccion``).
    """
    if "vista" not in st.session_state:
        st.session_state["vista"] = "dashboard"
    with st.sidebar:
        st.markdown(f"## {TITULO_APP}")
        st.caption("1C Company · tiendas de Rusia · 2013–2015")
        for llave, (icono, nombre, frase) in MENU.items():
            activa = st.session_state["vista"] == llave
            with st.container(border=True):
                st.markdown(f"#### {icono} {nombre}")
                st.caption(frase)
                if st.button("Abierta" if activa else "Abrir",
                             key=f"menu_{llave}", width="stretch",
                             type="primary" if activa else "secondary",
                             disabled=activa):
                    st.session_state["vista"] = llave
                    st.rerun()
    return st.session_state["vista"]
