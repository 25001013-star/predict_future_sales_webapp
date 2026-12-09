"""Tarjetas de KPIs del dashboard con variación contra el total."""

from __future__ import annotations

import streamlit as st

from services.data import cargar_catalogos


def _delta(valor: float, total: float, activos: bool) -> str | None:
    """Variación porcentual contra el total (solo con filtros)."""
    if not activos or not total:
        return None
    return f"{(valor - total) / total:+.1%} vs total"


def tarjetas_kpi(filtrado: dict, total: dict, activos: bool) -> None:
    """Dibuja los cuatro KPIs con su variación contra el total.

    Args:
        filtrado: KPIs con filtros.
        total: KPIs sin filtros.
        activos: Si hay filtros activos.
    """
    tiendas = cargar_catalogos()["tiendas"].set_index("shop_id")["nombre"]
    c = st.columns(4)
    c[0].metric("Unidades vendidas", f"{filtrado['unidades']:,.0f}",
                _delta(filtrado["unidades"], total["unidades"], activos),
                border=True)
    c[1].metric("Ingresos", f"₽ {filtrado['ingresos'] / 1e6:,.1f} M",
                _delta(filtrado["ingresos"], total["ingresos"], activos),
                border=True)
    c[2].metric("Unidades por mes (promedio)",
                f"{filtrado['promedio_mensual']:,.0f}",
                _delta(filtrado["promedio_mensual"],
                       total["promedio_mensual"], activos), border=True)
    lider = filtrado["tienda_lider"]
    nombre = tiendas.get(lider, "") if lider is not None else ""
    c[3].metric("Tienda con más ventas (ID)",
                str(lider) if lider is not None else "—",
                _delta(filtrado["unidades_lider"], total["unidades"],
                       activos),
                delta_color="off", border=True,
                help=f"{nombre}. La variación compara sus unidades contra "
                "el total.")
