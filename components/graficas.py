"""Gráficas de Plotly que se adaptan al tema activo (claro u oscuro).

Los colores categóricos los toma Streamlit de ``.streamlit/config.toml``
(``theme="streamlit"``); la escala secuencial del heatmap y el color
principal se eligen aquí según ``st.context.theme.type``.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from core.config import PALETA

ALTO: int = 380


def _tema() -> dict[str, object]:
    """Paleta del tema activo."""
    tipo = getattr(st.context.theme, "type", None) or "light"
    return PALETA.get(tipo, PALETA["light"])


def _mostrar(fig: go.Figure, titulo: str, alto: int = ALTO) -> None:
    """Aplica el estilo común y dibuja la figura a todo el ancho."""
    fig.update_layout(
        title={"text": titulo, "font": {"family": "Georgia, serif"}},
        height=alto, margin={"l": 10, "r": 10, "t": 60, "b": 10},
        hovermode="closest",
    )
    st.plotly_chart(fig, theme="streamlit", width="stretch")


def evolucion_mensual(serie: pd.DataFrame) -> None:
    """Serie de tiempo de unidades por mes, con diciembre resaltado."""
    t = _tema()
    fig = go.Figure()
    fig.add_scatter(x=serie["fecha"], y=serie["unidades"],
                    mode="lines+markers", name="Unidades",
                    line={"color": t["principal"], "width": 2.5},
                    customdata=serie["mes"],
                    hovertemplate="%{customdata}<br>%{y:,.0f} unidades"
                                  "<extra></extra>")
    dic = serie[serie["fecha"].dt.month == 12]
    fig.add_scatter(x=dic["fecha"], y=dic["unidades"], mode="markers",
                    name="Diciembre", marker={"size": 12, "symbol":
                                              "star"},
                    hoverinfo="skip")
    fig.update_yaxes(title="Unidades vendidas", tickformat=",")
    fig.update_xaxes(title=None, dtick="M3", tickformat="%b %Y")
    _mostrar(fig, "1 · Evolución mensual de las ventas")


def ventas_por_tienda(datos: pd.DataFrame) -> None:
    """Barras ordenadas de unidades por tienda."""
    fig = px.bar(datos, x="etiqueta", y="unidades",
                 labels={"etiqueta": "Tienda", "unidades": "Unidades"},
                 hover_data={"ingresos": ":,.0f"})
    fig.update_traces(marker_color=_tema()["principal"])
    fig.update_xaxes(tickangle=-60, title=None,
                     categoryorder="total descending")
    fig.update_yaxes(tickformat=",")
    _mostrar(fig, "2 · Ventas por tienda (ordenadas)", alto=460)


def ventas_por_categoria(datos: pd.DataFrame) -> None:
    """Barras horizontales de unidades por categoría."""
    fig = px.bar(datos.sort_values("unidades"), x="unidades",
                 y="categoria", color="grupo", orientation="h",
                 labels={"unidades": "Unidades", "categoria": "",
                         "grupo": "Grupo"})
    fig.update_xaxes(tickformat=",")
    _mostrar(fig, "3 · Ventas por categoría (top 20)", alto=520)


def productos_mas_vendidos(datos: pd.DataFrame) -> None:
    """Barras horizontales de los productos más vendidos."""
    fig = px.bar(datos.sort_values("unidades"), x="unidades",
                 y="etiqueta", orientation="h",
                 labels={"unidades": "Unidades", "etiqueta": ""},
                 hover_data={"ingresos": ":,.0f"})
    fig.update_traces(marker_color=_tema()["principal"])
    fig.update_xaxes(tickformat=",")
    _mostrar(fig, "3b · Productos más vendidos (top 15)", alto=480)


def mapa_calor(tabla: pd.DataFrame, por: str) -> None:
    """Heatmap de unidades por tienda (o grupo de categoría) y mes."""
    fig = px.imshow(tabla, aspect="auto",
                    color_continuous_scale=_tema()["secuencial"],
                    labels={"x": "Mes", "y": por.capitalize(),
                            "color": "Unidades"})
    fig.update_xaxes(tickangle=-60)
    _mostrar(fig, f"4 · Ventas por {por} y mes",
             alto=max(380, 26 * len(tabla) + 120))


def estacionalidad(datos: pd.DataFrame) -> None:
    """Promedio por mes del año: unidades e ingresos en dos paneles."""
    t = _tema()
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                        vertical_spacing=0.08,
                        subplot_titles=("Unidades promedio",
                                        "Ingresos promedio (₽)"))
    fig.add_bar(x=datos["mes"], y=datos["unidades"], row=1, col=1,
                name="Unidades", marker_color=t["principal"])
    fig.add_bar(x=datos["mes"], y=datos["ingresos"], row=2, col=1,
                name="Ingresos", marker_color=t["texto"], opacity=0.7)
    fig.update_yaxes(tickformat=",")
    fig.update_layout(showlegend=False)
    _mostrar(fig, "5 · Estacionalidad: promedio por mes del año",
             alto=520)
