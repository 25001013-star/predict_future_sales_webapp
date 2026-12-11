"""Carga de datos (con caché), filtros, agregaciones y cálculo de variables.

Esta capa no dibuja nada: solo devuelve DataFrames y diccionarios.
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass

import numpy as np
import pandas as pd
import streamlit as st

from core.config import DATA_DIR, MES_TEST, MESES_ES


# ---------------------------------------------------------------------
# Carga
# ---------------------------------------------------------------------
@st.cache_data(show_spinner="Cargando historial de ventas…")
def cargar_historial() -> pd.DataFrame:
    """Historial mensual agregado por mes, tienda y producto.

    Returns:
        DataFrame con unidades netas, unidades recortadas a [0, 20]
        (las que usa el modelo), ingresos y precio promedio.
    """
    h = pd.read_parquet(DATA_DIR / "historial_mensual.parquet")
    # int8 se desborda en operaciones como 2013 + mes // 12.
    return h.astype({"date_block_num": "int16", "shop_id": "int16",
                     "item_category_id": "int16"})


@st.cache_data
def cargar_catalogos() -> dict[str, pd.DataFrame]:
    """Catálogos de tiendas, categorías y productos, con etiquetas.

    Returns:
        Diccionario con ``tiendas``, ``categorias``, ``productos`` y
        ``pares_test``. Cada catálogo trae una columna ``etiqueta``
        con el formato ``ID · nombre``.
    """
    tiendas = pd.read_parquet(DATA_DIR / "tiendas.parquet")
    tiendas = tiendas[tiendas["duplicada_de"].isna()].copy()
    tiendas["etiqueta"] = (tiendas["shop_id"].astype(str) + " · "
                           + tiendas["nombre"])
    categorias = pd.read_parquet(DATA_DIR / "categorias.parquet")
    categorias["etiqueta"] = (categorias["item_category_id"].astype(str)
                              + " · " + categorias["categoria"])
    productos = pd.read_parquet(DATA_DIR / "productos.parquet")
    productos["etiqueta"] = (productos["item_id"].astype(str) + " · "
                             + productos["nombre"].str.slice(0, 55))
    pares = pd.read_parquet(DATA_DIR / "pares_test.parquet")
    return {"tiendas": tiendas, "categorias": categorias,
            "productos": productos, "pares_test": pares}


def etiqueta_mes(mes: int) -> str:
    """Convierte ``date_block_num`` en texto, por ejemplo ``Nov 2015``."""
    return f"{MESES_ES[mes % 12]} {2013 + mes // 12}"


# ---------------------------------------------------------------------
# Dashboard: filtros y agregaciones
# ---------------------------------------------------------------------
@dataclass(frozen=True)
class Filtros:
    """Filtros del dashboard (tuplas para que sean llaves de caché)."""

    tiendas: tuple[int, ...] = ()
    categorias: tuple[int, ...] = ()
    mes_inicio: int = 0
    mes_fin: int = 33

    @property
    def activos(self) -> bool:
        """Indica si hay algún filtro distinto del total."""
        return bool(self.tiendas or self.categorias
                    or self.mes_inicio > 0 or self.mes_fin < 33)


@st.cache_data(show_spinner=False)
def filtrar(filtros: Filtros) -> pd.DataFrame:
    """Aplica los filtros al historial.

    Args:
        filtros: Tiendas, categorías y rango de meses.

    Returns:
        Historial filtrado.
    """
    h = cargar_historial()
    mask = h["date_block_num"].between(filtros.mes_inicio, filtros.mes_fin)
    if filtros.tiendas:
        mask &= h["shop_id"].isin(filtros.tiendas)
    if filtros.categorias:
        mask &= h["item_category_id"].isin(filtros.categorias)
    return h[mask]


def kpis(datos: pd.DataFrame) -> dict[str, object]:
    """Calcula los indicadores clave de un conjunto de datos.

    Args:
        datos: Historial (filtrado o total).

    Returns:
        Unidades, ingresos, promedio mensual y tienda líder.
    """
    meses = datos["date_block_num"].nunique() or 1
    por_tienda = datos.groupby("shop_id")["unidades"].sum()
    lider = int(por_tienda.idxmax()) if len(por_tienda) else None
    return {
        "unidades": float(datos["unidades"].sum()),
        "ingresos": float(datos["ingresos"].sum()),
        "promedio_mensual": float(datos["unidades"].sum()) / meses,
        "tienda_lider": lider,
        "unidades_lider": float(por_tienda.max()) if lider is not None
        else 0.0,
    }


def serie_mensual(datos: pd.DataFrame) -> pd.DataFrame:
    """Unidades e ingresos por mes, con etiqueta de mes."""
    s = (datos.groupby("date_block_num")[["unidades", "ingresos"]].sum()
         .reset_index())
    s["mes"] = s["date_block_num"].map(etiqueta_mes)
    s["fecha"] = pd.to_datetime({"year": 2013 + s["date_block_num"] // 12,
                                 "month": s["date_block_num"] % 12 + 1,
                                 "day": 1})
    return s


def por_tienda(datos: pd.DataFrame) -> pd.DataFrame:
    """Unidades e ingresos por tienda, ordenados de mayor a menor."""
    tiendas = cargar_catalogos()["tiendas"][["shop_id", "etiqueta"]]
    t = (datos.groupby("shop_id")[["unidades", "ingresos"]].sum()
         .reset_index().merge(tiendas, on="shop_id", how="left"))
    return t.sort_values("unidades", ascending=False)


def por_categoria(datos: pd.DataFrame, top: int = 20) -> pd.DataFrame:
    """Unidades por categoría (nombre en español), las ``top`` mayores."""
    cats = cargar_catalogos()["categorias"]
    c = (datos.groupby("item_category_id")[["unidades", "ingresos"]].sum()
         .reset_index().merge(cats, on="item_category_id", how="left"))
    return c.nlargest(top, "unidades")


def top_productos(datos: pd.DataFrame, top: int = 15) -> pd.DataFrame:
    """Productos más vendidos, con su ID y nombre."""
    prods = cargar_catalogos()["productos"][["item_id", "etiqueta"]]
    p = (datos.groupby("item_id")[["unidades", "ingresos"]].sum()
         .nlargest(top, "unidades").reset_index())
    return p.merge(prods, on="item_id", how="left")


def matriz_calor(datos: pd.DataFrame, por: str, top: int = 20
                 ) -> pd.DataFrame:
    """Matriz (fila = tienda o grupo de categoría, columna = mes).

    Args:
        datos: Historial filtrado.
        por: ``"tienda"`` o ``"categoria"``.
        top: Número de filas (las de más ventas).

    Returns:
        DataFrame ancho con las unidades por mes.
    """
    cat = cargar_catalogos()
    if por == "tienda":
        d = datos.merge(cat["tiendas"][["shop_id", "etiqueta"]],
                        on="shop_id")
        llave = "etiqueta"
    else:
        d = datos.merge(cat["categorias"][["item_category_id", "grupo"]],
                        on="item_category_id")
        llave = "grupo"
    tabla = d.pivot_table(index=llave, columns="date_block_num",
                          values="unidades", aggfunc="sum", fill_value=0)
    tabla = tabla.loc[tabla.sum(axis=1).nlargest(top).index]
    tabla.columns = [etiqueta_mes(int(m)) for m in tabla.columns]
    return tabla


def estacionalidad(datos: pd.DataFrame) -> pd.DataFrame:
    """Promedio de unidades e ingresos por mes del año."""
    s = serie_mensual(datos)
    s["mes_anio"] = s["date_block_num"] % 12
    e = (s.groupby("mes_anio")[["unidades", "ingresos"]].mean()
         .reset_index())
    e["mes"] = e["mes_anio"].map(lambda m: MESES_ES[m])
    return e


def tabla_detalle(datos: pd.DataFrame) -> pd.DataFrame:
    """Datos filtrados agregados por mes, tienda y categoría."""
    cat = cargar_catalogos()
    d = (datos.groupby(["date_block_num", "shop_id", "item_category_id"])
         [["unidades", "ingresos"]].sum().reset_index())
    d = (d.merge(cat["tiendas"][["shop_id", "nombre"]], on="shop_id")
         .merge(cat["categorias"][["item_category_id", "categoria"]],
                on="item_category_id"))
    d["mes"] = d["date_block_num"].map(etiqueta_mes)
    d = d.rename(columns={"nombre": "tienda"})
    return d[["mes", "shop_id", "tienda", "categoria", "unidades",
              "ingresos"]]


# ---------------------------------------------------------------------
# Predicción: cálculo de las variables del modelo desde el historial
# ---------------------------------------------------------------------
@st.cache_resource(show_spinner="Preparando tablas de historial…")
def tablas_lags() -> dict[str, object]:
    """Tablas agregadas para calcular los lags (igual que el pipeline).

    Returns:
        Diccionarios indexados por llaves de mes, producto, tienda y
        categoría, más el primer mes de venta de productos y pares.
    """
    h = cargar_historial()
    y = "unidades_modelo"
    item = h.groupby(["date_block_num", "item_id"]).agg(
        cnt=(y, "sum"), precio=("precio", "mean"))
    return {
        "par": h.set_index(["date_block_num", "shop_id", "item_id"])[y],
        "item": item["cnt"],
        "precio": item["precio"].reset_index(),
        "tienda": h.groupby(["date_block_num", "shop_id"])[y].sum(),
        "cat": h.groupby(["date_block_num", "item_category_id"])[y].sum(),
        "tienda_cat": h.groupby(
            ["date_block_num", "shop_id", "item_category_id"])[y].sum(),
        "primer_item": h.groupby("item_id")["date_block_num"].min(),
        "primer_par": h.groupby(["shop_id", "item_id"])[
            "date_block_num"].min(),
        "categoria_de": cargar_catalogos()["productos"].set_index(
            "item_id")["item_category_id"],
    }


def _valor(serie: pd.Series, llave: tuple) -> float:
    """Valor de una serie indexada o 0 si la llave no existe."""
    try:
        return float(serie.loc[llave])
    except KeyError:
        return 0.0


def calcular_variables(shop_id: int, item_id: int, mes: int
                       ) -> dict[str, float | int | None]:
    """Calcula las 24 variables del modelo para un par y un mes.

    Replica el operador ``LagFeatureBuilder`` del Proyecto 2: usa solo
    los meses anteriores a ``mes``.

    Args:
        shop_id: ID de la tienda.
        item_id: ID del producto.
        mes: Mes a predecir (``date_block_num``).

    Returns:
        Diccionario con las 24 variables (``None`` si no existe el dato).
    """
    t = tablas_lags()
    cat = int(t["categoria_de"].get(item_id, -1))
    v: dict[str, float | int | None] = {
        "date_block_num": mes, "shop_id": shop_id, "item_id": item_id,
        "item_category_id": cat if cat >= 0 else None,
    }
    for k in (1, 2, 3, 6, 12):
        v[f"cnt_lag_{k}"] = _valor(t["par"], (mes - k, shop_id, item_id))
        v[f"item_cnt_lag_{k}"] = _valor(t["item"], (mes - k, item_id))
    for k in (1, 12):
        v[f"shop_cnt_lag_{k}"] = _valor(t["tienda"], (mes - k, shop_id))
        v[f"shop_cat_cnt_lag_{k}"] = _valor(t["tienda_cat"],
                                            (mes - k, shop_id, cat))
    v["cat_cnt_lag_1"] = _valor(t["cat"], (mes - 1, cat))

    precios = t["precio"]
    previos = precios[(precios["item_id"] == item_id)
                      & (precios["date_block_num"] < mes)]
    v["item_price_last"] = (
        float(previos.loc[previos["date_block_num"].idxmax(), "precio"])
        if len(previos) else None)
    primer_item = t["primer_item"].get(item_id)
    v["item_age"] = (float(mes - primer_item)
                     if primer_item is not None and primer_item < mes
                     else None)
    primer_par = t["primer_par"].get((shop_id, item_id))
    v["pair_age"] = (float(mes - primer_par)
                     if primer_par is not None and primer_par < mes
                     else None)
    v["month"] = mes % 12
    v["days_in_month"] = calendar.monthrange(2013 + mes // 12,
                                             mes % 12 + 1)[1]
    return v


def venta_real(shop_id: int, item_id: int, mes: int) -> float | None:
    """Unidades reales (recortadas) del par en ``mes``, si el mes existe."""
    if mes >= MES_TEST:
        return None
    return _valor(tablas_lags()["par"], (mes, shop_id, item_id))


@st.cache_data
def rangos_observados() -> dict[str, tuple[float, float]]:
    """Rango observado de cada variable continua (para los sliders)."""
    t = tablas_lags()
    precio = t["precio"]["precio"]
    return {
        "cnt_lag": (0.0, 20.0),
        "item_cnt_lag": (0.0, float(t["item"].max())),
        "shop_cnt_lag": (0.0, float(t["tienda"].max())),
        "cat_cnt_lag": (0.0, float(t["cat"].max())),
        "shop_cat_cnt_lag": (0.0, float(t["tienda_cat"].max())),
        "item_price_last": (float(np.floor(precio.min())),
                            float(np.ceil(precio.max()))),
        "age": (1.0, float(MES_TEST)),
    }


@st.cache_data
def par_tipico() -> tuple[int, int]:
    """Combinación típica: la tienda y el producto más frecuentes.

    Se usa como valor inicial de los formularios y al agregar un par,
    como pide el enunciado (valor más frecuente de las categóricas).

    Returns:
        ``(shop_id, item_id)`` con más registros en el historial.
    """
    h = cargar_historial()
    return (int(h["shop_id"].mode().iloc[0]),
            int(h["item_id"].mode().iloc[0]))
