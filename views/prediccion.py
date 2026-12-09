"""Vista Predicción: una o varias combinaciones tienda-producto.

Los lags, el precio y las antigüedades se calculan automáticamente
desde el historial para la tienda, el producto y el mes elegidos (igual
que el pipeline del Proyecto 2); el usuario puede ajustarlos.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components import formularios as fm
from core.config import (
    ETIQUETAS,
    MAX_PARES,
    MES_TEST,
    PARES_DEMO,
    SECCIONES,
)
from services import api, validacion
from services.data import (
    calcular_variables,
    cargar_catalogos,
    etiqueta_mes,
    venta_real,
)


def _nombres(shop: int, item: int) -> tuple[str, str]:
    """Etiquetas de tienda y producto."""
    cat = cargar_catalogos()
    t = cat["tiendas"].set_index("shop_id")["etiqueta"].get(shop, shop)
    p = cat["productos"].set_index("item_id")["etiqueta"].get(item, item)
    return str(t), str(p)


def _mostrar_error(error: api.ErrorAPI) -> None:
    """Mensaje claro según el tipo de error del API."""
    titulos = {
        "conexion": "El API no está corriendo",
        "timeout": "El API tardó demasiado",
        "rechazo": "El API rechazó los datos (422)",
        "servidor": "Error interno del API",
    }
    st.error(f"**{titulos.get(error.tipo, 'Error')}.** {error.mensaje}",
             icon=":material/error:")


@st.dialog("Predicción de ventas del mes")
def _modal_uno(res: dict, fila: dict) -> None:
    """Modal con la predicción de un par."""
    tienda, producto = _nombres(fila["shop_id"], fila["item_id"])
    st.metric("Ventas estimadas", f"{res['item_cnt_month']:.2f} unidades")
    st.markdown(f"**Tienda:** {tienda}  \n**Producto:** {producto}  \n"
                f"**Mes:** {etiqueta_mes(fila['date_block_num'])}")
    st.markdown(f"**Fecha y hora:** {api.formato_fecha(res['timestamp'])}"
                f"  \n**UUID:** `{res['uuid']}`")
    real = venta_real(fila["shop_id"], fila["item_id"],
                      fila["date_block_num"])
    if real is not None:
        st.info(f"Venta real de ese mes: **{real:.0f} unidades** "
                "(recortada a [0, 20], como el objetivo del modelo).")


@st.dialog("Predicción de varios pares", width="large")
def _modal_varios(resultados: list[dict], filas: list[dict]) -> None:
    """Modal con la tabla de resultados del lote."""
    registros = []
    for j, (res, fila) in enumerate(zip(resultados, filas), start=1):
        tienda, producto = _nombres(fila["shop_id"], fila["item_id"])
        pred = res.get("item_cnt_month")
        registros.append({
            "Par": f"Par {j}",
            "Tienda": tienda,
            "Producto": producto,
            "Mes": etiqueta_mes(fila["date_block_num"]),
            "Predicción (unidades)": None if pred is None
            else round(pred, 2),
            "Fecha": api.formato_fecha(res["timestamp"]),
            "UUID": res["uuid"],
            "Error": res.get("error") or "",
        })
    st.dataframe(pd.DataFrame(registros), hide_index=True,
                 width="stretch")


def _un_par() -> None:
    """Formulario de una combinación tienda-producto."""
    shop0, item0 = PARES_DEMO[0]
    todos = st.toggle("Buscar en todo el catálogo (22,170 productos). Si "
                      "no, solo los 5,100 productos de test.csv",
                      key="uno_todos")
    fila: dict = {}
    with st.expander("Tienda y producto", expanded=True):
        shop = fm.select_tienda("uno", shop0)
        item = fm.select_producto("uno", item0, todos=todos)
        fila["item_category_id"] = fm.mostrar_categoria("uno", item)
    with st.expander("Mes a predecir", expanded=True):
        mes = fm.selector_mes("uno", MES_TEST)
        mes_anio, dias = validacion.calendario(mes)
        c1, c2 = st.columns(2)
        c1.text_input(ETIQUETAS["month"], value=f"{mes_anio} · "
                      f"{etiqueta_mes(mes).split()[0]}", disabled=True)
        c2.text_input(ETIQUETAS["days_in_month"], value=str(dias),
                      disabled=True)
    base = calcular_variables(shop, item, mes)
    fila.update({"date_block_num": mes, "shop_id": shop, "item_id": item,
                 "month": mes_anio, "days_in_month": dias})
    prefijo = f"uno_{shop}_{item}_{mes}"
    for titulo, variables in fm.secciones_editables():
        with st.expander(titulo):
            fm.variables_seccion(variables, prefijo, base, fila,
                                 slider=True)
    st.caption("Los valores iniciales se calcularon con el historial de "
               "ventas de este par; puedes ajustarlos antes de predecir.")

    if st.button("Predecir", type="primary", icon=":material/bolt:"):
        problemas = validacion.revisar(fila)
        if problemas:
            st.error("Revisa los datos: " + " ".join(problemas))
            return
        try:
            with st.spinner("Consultando el API…"):
                res = api.predecir_uno(fila)
        except api.ErrorAPI as error:
            _mostrar_error(error)
            return
        _modal_uno(res, fila)


def _estado_pares() -> list[dict]:
    """Lista de pares de la matriz (inicia con un par típico)."""
    if "pares" not in st.session_state:
        shop, item = PARES_DEMO[0]
        st.session_state["pares"] = [{"pid": 0, "shop": shop, "item": item}]
        st.session_state["siguiente_pid"] = 1
    return st.session_state["pares"]


def _agregar_par() -> None:
    """Agrega al final el siguiente par de ejemplo."""
    pid = st.session_state["siguiente_pid"]
    shop, item = PARES_DEMO[pid % len(PARES_DEMO)]
    st.session_state["pares"].append({"pid": pid, "shop": shop,
                                      "item": item})
    st.session_state["siguiente_pid"] = pid + 1


def _quitar_par() -> None:
    """Quita el último par."""
    st.session_state["pares"].pop()


def _varios_pares() -> None:
    """Matriz de varias combinaciones (filas = variables)."""
    pares = _estado_pares()
    n = len(pares)
    b1, b2, _ = st.columns([1, 1, 6])
    b1.button("", icon=":material/add:", on_click=_agregar_par,
              disabled=n >= MAX_PARES, help="Agregar un par de ejemplo",
              width="stretch")
    b2.button("", icon=":material/remove:", on_click=_quitar_par,
              disabled=n <= 1, help="Quitar el último par",
              width="stretch")
    anchos = [1.4] + [1.0] * n
    encabezado = st.columns(anchos)
    encabezado[0].markdown("**Variable**")
    for j in range(n):
        encabezado[j + 1].markdown(f"**Par {j + 1}**")

    filas = [dict() for _ in pares]
    sel: list[tuple[int, int, int]] = []
    with st.expander(SECCIONES[0][0], expanded=True):
        cols = st.columns(anchos)
        cols[0].caption(ETIQUETAS["shop_id"])
        tiendas = []
        for j, p in enumerate(pares):
            with cols[j + 1]:
                tiendas.append(fm.select_tienda(f"m{p['pid']}", p["shop"],
                                                oculta=True))
        cols = st.columns(anchos)
        cols[0].caption(ETIQUETAS["item_id"])
        items = []
        for j, p in enumerate(pares):
            with cols[j + 1]:
                items.append(fm.select_producto(f"m{p['pid']}", p["item"],
                                                oculta=True))
        cols = st.columns(anchos)
        cols[0].caption(ETIQUETAS["item_category_id"])
        for j, p in enumerate(pares):
            with cols[j + 1]:
                filas[j]["item_category_id"] = fm.mostrar_categoria(
                    f"m{p['pid']}", items[j], oculta=True)
    with st.expander(SECCIONES[1][0], expanded=True):
        cols = st.columns(anchos)
        cols[0].caption(ETIQUETAS["date_block_num"])
        for j, p in enumerate(pares):
            with cols[j + 1]:
                mes = fm.selector_mes(f"m{p['pid']}", MES_TEST, oculta=True)
            sel.append((tiendas[j], items[j], mes))
        cols = st.columns(anchos)
        cols[0].caption(f"{ETIQUETAS['month']} / "
                        f"{ETIQUETAS['days_in_month']}")
        for j, (_, _, mes) in enumerate(sel):
            mes_anio, dias = validacion.calendario(mes)
            cols[j + 1].markdown(f"{mes_anio} · {dias} días")
            filas[j].update({"date_block_num": mes, "shop_id": sel[j][0],
                             "item_id": sel[j][1], "month": mes_anio,
                             "days_in_month": dias})

    bases = [calcular_variables(*s) for s in sel]
    prefijos = [f"m{p['pid']}_{s[0]}_{s[1]}_{s[2]}"
                for p, s in zip(pares, sel)]
    for titulo, variables in fm.secciones_editables():
        with st.expander(titulo):
            for var in variables:
                cols = st.columns(anchos)
                cols[0].caption(ETIQUETAS[var])
                for j in range(n):
                    with cols[j + 1]:
                        fm.control_variable(var, prefijos[j], bases[j],
                                            filas[j], slider=False,
                                            oculta=True)

    if st.button(f"Predecir {n} par{'es' if n > 1 else ''}",
                 type="primary", icon=":material/bolt:"):
        for j, fila in enumerate(filas, start=1):
            problemas = validacion.revisar(fila)
            if problemas:
                st.error(f"Par {j}: " + " ".join(problemas))
                return
        try:
            with st.spinner("Consultando el API…"):
                resultados = api.predecir_varios(filas)
        except api.ErrorAPI as error:
            _mostrar_error(error)
            return
        _modal_varios(resultados, filas)


def mostrar() -> None:
    """Arma la pantalla de predicción con sus dos modos."""
    st.title("Predicción de ventas del mes")
    st.caption("Estima `item_cnt_month` (unidades del mes) con el modelo "
               "XGBoost del Proyecto 2, servido por el API.")
    uno, varios = st.tabs([":material/looks_one: Una combinación",
                           ":material/view_column: Varias combinaciones"])
    with uno:
        _un_par()
    with varios:
        _varios_pares()
