"""Controles del formulario de predicción (uno y varios pares).

Cada variable usa el control que pide su tipo:

* continua (lags, precio): slider en el formulario de un par y campo
  numérico en la matriz de varios pares;
* discreta de conteo (antigüedades): campo numérico con flechas;
* categórica o ID (tienda, producto, categoría): lista desplegable con
  búsqueda que muestra el nombre y envía el ID.

Los valores iniciales salen del historial (lags calculados igual que en
el pipeline). Las variables derivadas (categoría, mes del año y días)
no se editan, para evitar combinaciones imposibles.
"""

from __future__ import annotations

import streamlit as st

from core.config import ETIQUETAS, MES_TEST, OPCIONALES, SECCIONES
from services import validacion
from services.data import (
    cargar_catalogos,
    etiqueta_mes,
    rangos_observados,
)

MESES_PREDICCION: list[int] = list(range(1, MES_TEST + 1))


def _rango(var: str) -> tuple[float, float]:
    """Rango observado de una variable continua."""
    r = rangos_observados()
    if var == "item_price_last":
        return r["item_price_last"]
    for prefijo in ("shop_cat_cnt_lag", "item_cnt_lag", "shop_cnt_lag",
                    "cat_cnt_lag", "cnt_lag"):
        if var.startswith(prefijo):
            return r[prefijo]
    return r["age"]


def _tope(var: str, fila: dict) -> float:
    """Máximo coherente de una variable según los valores ya elegidos."""
    if var.startswith("cnt_lag_"):
        return validacion.max_lag_par(fila, int(var.rsplit("_", 1)[1]))
    if var.startswith("shop_cat_cnt_lag_"):
        return validacion.max_tienda_cat(fila, var)
    if var in ("item_age", "pair_age"):
        return float(validacion.max_edad(fila, var))
    return _rango(var)[1]


def _preparar_estado(clave: str, valor: float, minimo: float,
                     maximo: float) -> None:
    """Fija el valor inicial del control o lo acota a su rango actual.

    El valor se guarda en ``st.session_state`` antes de crear el
    control (sin pasar ``value``), para que Streamlit no advierta un
    conflicto entre el valor por defecto y el estado.
    """
    actual = st.session_state.get(clave)
    base = valor if actual is None else actual
    st.session_state[clave] = min(max(float(base), minimo), maximo)


def _numero(var: str, clave: str, valor: float, fila: dict,
            slider: bool, etiqueta: str, oculta: bool) -> float:
    """Control de una variable numérica (continua o de conteo)."""
    minimo = 1.0 if var in ("item_age", "pair_age") else _rango(var)[0]
    maximo = max(_tope(var, fila), minimo)
    vis = "collapsed" if oculta else "visible"
    if maximo <= minimo:
        st.number_input(etiqueta, value=minimo, disabled=True,
                        key=f"{clave}_fijo", label_visibility=vis,
                        help="Fijo por coherencia con las demás variables")
        return minimo
    _preparar_estado(clave, valor, minimo, maximo)
    formato = "%.0f"
    if slider and var not in ("item_age", "pair_age"):
        return st.slider(etiqueta, minimo, maximo, step=1.0, key=clave,
                         format=formato, label_visibility=vis)
    return st.number_input(etiqueta, minimo, maximo, step=1.0, key=clave,
                           format=formato, label_visibility=vis)


def control_variable(var: str, prefijo: str, base: dict, fila: dict,
              slider: bool, oculta: bool = False) -> None:
    """Dibuja el control de una variable editable y la guarda en ``fila``.

    Args:
        var: Nombre de la variable del modelo.
        prefijo: Prefijo único de las llaves de los controles.
        base: Valores calculados desde el historial (iniciales).
        fila: Diccionario donde se guarda el valor elegido.
        slider: Usar slider para las continuas (formulario de un par).
        oculta: Ocultar la etiqueta (matriz de varios pares).
    """
    etiqueta = ETIQUETAS[var]
    clave = f"{prefijo}_{var}"
    if var in OPCIONALES:
        na = st.checkbox("No disponible" if not oculta else "N/D",
                         value=base[var] is None, key=f"{clave}_na",
                         help="Se envía como null y el pipeline lo imputa")
        if na:
            fila[var] = None
            if not oculta:
                st.caption(f"{etiqueta}: no disponible (null)")
            return
        inicial = base[var] if base[var] is not None else (
            _rango(var)[0] if var == "item_price_last" else 1.0)
    else:
        inicial = base[var]
    fila[var] = _numero(var, clave, inicial, fila, slider, etiqueta,
                        oculta)


def opciones_productos(todos: bool) -> list[int]:
    """IDs de producto para la lista: los de ``test.csv`` o todos."""
    cat = cargar_catalogos()
    if todos:
        return cat["productos"]["item_id"].tolist()
    return sorted(cat["pares_test"]["item_id"].unique().tolist())


def select_tienda(prefijo: str, shop: int, oculta: bool = False) -> int:
    """Lista de tiendas con búsqueda (muestra ``ID · nombre``).

    Args:
        prefijo: Prefijo de la llave del control.
        shop: Tienda inicial.
        oculta: Ocultar la etiqueta (matriz).

    Returns:
        ID de la tienda elegida.
    """
    cat = cargar_catalogos()["tiendas"]
    tiendas = dict(zip(cat["shop_id"], cat["etiqueta"]))
    opciones = list(tiendas)
    return st.selectbox(ETIQUETAS["shop_id"], opciones,
                        index=opciones.index(shop),
                        format_func=tiendas.get, key=f"{prefijo}_shop",
                        label_visibility="collapsed" if oculta
                        else "visible")


def select_producto(prefijo: str, item: int, oculta: bool = False,
                    todos: bool = False) -> int:
    """Lista de productos con búsqueda (muestra ``ID · nombre``).

    Args:
        prefijo: Prefijo de la llave del control.
        item: Producto inicial.
        oculta: Ocultar la etiqueta (matriz).
        todos: Todo el catálogo en lugar de los productos de test.

    Returns:
        ID del producto elegido.
    """
    cat = cargar_catalogos()["productos"]
    productos = dict(zip(cat["item_id"], cat["etiqueta"]))
    opciones = opciones_productos(todos)
    actual = st.session_state.get(f"{prefijo}_item", item)
    if actual not in opciones:
        opciones = [actual] + opciones
    return st.selectbox(ETIQUETAS["item_id"], opciones,
                        index=opciones.index(actual),
                        format_func=productos.get, key=f"{prefijo}_item",
                        label_visibility="collapsed" if oculta
                        else "visible")


def selector_mes(prefijo: str, mes: int, oculta: bool = False) -> int:
    """Lista del mes a predecir (1 = feb-2013 … 34 = nov-2015)."""
    return st.selectbox(
        ETIQUETAS["date_block_num"], MESES_PREDICCION,
        index=MESES_PREDICCION.index(mes),
        format_func=lambda m: f"{etiqueta_mes(m)} ({m})"
        + (" · test" if m == MES_TEST else ""),
        key=f"{prefijo}_mes",
        label_visibility="collapsed" if oculta else "visible")


def mostrar_categoria(prefijo: str, item: int, oculta: bool = False
                      ) -> int | None:
    """Muestra (sin permitir editar) la categoría del producto.

    Args:
        prefijo: Prefijo de la llave del control.
        item: ID del producto.
        oculta: Ocultar la etiqueta (matriz).

    Returns:
        ID de la categoría (se deriva del producto).
    """
    cat = cargar_catalogos()
    cat_id = cat["productos"].set_index("item_id")["item_category_id"].get(
        item)
    nombres = cat["categorias"].set_index("item_category_id")["etiqueta"]
    texto = nombres.get(cat_id, "Sin categoría")
    st.selectbox(ETIQUETAS["item_category_id"], [texto], disabled=True,
                 key=f"{prefijo}_cat_{item}",
                 label_visibility="collapsed" if oculta else "visible",
                 help="Se deriva del producto: no se puede combinar con "
                      "otra categoría")
    return None if cat_id is None else int(cat_id)


def variables_seccion(variables: list[str], prefijo: str, base: dict,
                      fila: dict, slider: bool, oculta: bool = False
                      ) -> None:
    """Dibuja los controles editables de una sección."""
    for var in variables:
        if var in ("shop_id", "item_id", "item_category_id",
                   "date_block_num", "month", "days_in_month"):
            continue
        control_variable(var, prefijo, base, fila, slider, oculta)


def secciones_editables() -> list[tuple[str, list[str]]]:
    """Secciones del formulario que tienen variables editables."""
    return [(t, vs) for t, vs in SECCIONES
            if t not in ("Tienda y producto", "Mes a predecir")]
