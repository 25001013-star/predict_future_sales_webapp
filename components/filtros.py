"""Filtros horizontales del dashboard (tienda, categoría y fechas)."""

from __future__ import annotations

import streamlit as st

from services.data import Filtros, cargar_catalogos, etiqueta_mes


def barra_filtros() -> Filtros:
    """Dibuja los filtros en una fila y devuelve la selección.

    Returns:
        Filtros de tienda, categoría y rango de meses.
    """
    cat = cargar_catalogos()
    tiendas = dict(zip(cat["tiendas"]["shop_id"],
                       cat["tiendas"]["etiqueta"]))
    categorias = dict(zip(cat["categorias"]["item_category_id"],
                          cat["categorias"]["etiqueta"]))
    c1, c2, c3 = st.columns([1.2, 1.2, 1.6])
    sel_t = c1.multiselect("Tienda", list(tiendas),
                           format_func=tiendas.get,
                           placeholder="Todas las tiendas")
    sel_c = c2.multiselect("Categoría de producto", list(categorias),
                           format_func=categorias.get,
                           placeholder="Todas las categorías")
    ini, fin = c3.select_slider("Rango de fechas", options=list(range(34)),
                                value=(0, 33), format_func=etiqueta_mes)
    return Filtros(tuple(sorted(sel_t)), tuple(sorted(sel_c)), ini, fin)
