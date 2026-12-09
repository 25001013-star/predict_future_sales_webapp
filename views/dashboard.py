"""Vista Dashboard: analítica de las ventas históricas.

Funciona sin el API: solo usa los datos agregados de ``data/``.
"""

from __future__ import annotations

import streamlit as st

from components import graficas
from components.filtros import barra_filtros
from components.kpis import tarjetas_kpi
from core.config import COLUMNAS_ES
from services import data


def mostrar() -> None:
    """Arma la pantalla del dashboard."""
    st.title("Dashboard de ventas")
    st.caption("Ventas históricas de 1C Company, enero 2013 a octubre "
               "2015. Unidades netas (ventas menos devoluciones) e "
               "ingresos en rublos (₽).")

    filtros = barra_filtros()
    datos = data.filtrar(filtros)
    if datos.empty:
        st.warning("No hay ventas con esos filtros. Prueba con otra "
                   "combinación de tienda, categoría o fechas.")
        return
    total = data.kpis(data.cargar_historial())
    tarjetas_kpi(data.kpis(datos), total, filtros.activos)

    graficas.evolucion_mensual(data.serie_mensual(datos))
    graficas.ventas_por_tienda(data.por_tienda(datos))
    graficas.ventas_por_categoria(data.por_categoria(datos))
    graficas.productos_mas_vendidos(data.top_productos(datos))

    por = st.segmented_control("Heatmap por", ["tienda", "categoría"],
                               default="tienda", key="heatmap_por")
    por = por or "tienda"
    graficas.mapa_calor(
        data.matriz_calor(datos, "tienda" if por == "tienda"
                          else "categoria"), por)
    graficas.estacionalidad(data.estacionalidad(datos))

    with st.expander("Ver datos filtrados (por mes, tienda y categoría)"):
        tabla = data.tabla_detalle(datos).rename(columns=COLUMNAS_ES)
        st.dataframe(
            tabla, hide_index=True, width="stretch",
            column_config={
                "Unidades vendidas": st.column_config.NumberColumn(
                    format="%,.0f"),
                "Ingresos (₽)": st.column_config.NumberColumn(
                    format="%,.0f"),
            })
        st.caption(f"{len(tabla):,} filas")
