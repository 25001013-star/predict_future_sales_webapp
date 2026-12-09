"""Reglas de coherencia entre variables (el API no las valida).

El formulario usa estas reglas para limitar los controles y evitar
combinaciones imposibles; ``revisar`` sirve como última verificación
antes de llamar al API.
"""

from __future__ import annotations

import calendar

from core.config import MAX_LAG_PAR

# Lag del par <= lag del producto (las ventas de una tienda no pueden
# superar las del producto en toda la cadena).
PARES_LAG: list[tuple[str, str]] = [
    (f"cnt_lag_{k}", f"item_cnt_lag_{k}") for k in (1, 2, 3, 6, 12)
]
# Categoría en la tienda <= tienda y <= categoría (mismo rezago).
TIENDA_CAT: list[tuple[str, list[str]]] = [
    ("shop_cat_cnt_lag_1", ["shop_cnt_lag_1", "cat_cnt_lag_1"]),
    ("shop_cat_cnt_lag_12", ["shop_cnt_lag_12"]),
]


def calendario(mes: int) -> tuple[int, int]:
    """Mes del año y días del mes que corresponden a ``mes``."""
    return mes % 12, calendar.monthrange(2013 + mes // 12, mes % 12 + 1)[1]


def max_lag_par(fila: dict, k: int) -> float:
    """Máximo permitido para ``cnt_lag_k`` según el lag del producto."""
    return min(MAX_LAG_PAR, float(fila.get(f"item_cnt_lag_{k}") or 0))


def max_tienda_cat(fila: dict, columna: str) -> float:
    """Máximo permitido para un lag de categoría en la tienda."""
    limites = dict(TIENDA_CAT)[columna]
    return min(float(fila.get(c) or 0) for c in limites)


def max_edad(fila: dict, columna: str) -> int:
    """Máximo de antigüedad: el mes a predecir (y el producto, para el par).

    Args:
        fila: Valores del formulario.
        columna: ``item_age`` o ``pair_age``.

    Returns:
        Valor máximo coherente.
    """
    tope = int(fila["date_block_num"])
    if columna == "pair_age" and fila.get("item_age") is not None:
        tope = min(tope, int(fila["item_age"]))
    return max(tope, 1)


def revisar(fila: dict) -> list[str]:
    """Lista de incoherencias de una fila (vacía si todo está bien).

    Args:
        fila: Las 24 variables (``None`` = no disponible).

    Returns:
        Mensajes en español.
    """
    problemas: list[str] = []
    mes, dias = calendario(int(fila["date_block_num"]))
    if fila["month"] != mes or fila["days_in_month"] != dias:
        problemas.append("El mes del año o los días no corresponden al "
                         "mes a predecir.")
    for par, prod in PARES_LAG:
        if float(fila[par]) > float(fila[prod]):
            problemas.append(f"{par} no puede superar a {prod}.")
    for col, limites in TIENDA_CAT:
        if any(float(fila[col]) > float(fila[c]) for c in limites):
            problemas.append(f"{col} no puede superar a "
                             f"{' ni '.join(limites)}.")
    edad_p, edad_par = fila.get("item_age"), fila.get("pair_age")
    if edad_par is not None and edad_p is None:
        problemas.append("Si el par tiene antigüedad, el producto también.")
    if (edad_p is not None and edad_par is not None
            and edad_par > edad_p):
        problemas.append("La antigüedad del par no puede superar la del "
                         "producto.")
    if edad_p is not None and edad_p > fila["date_block_num"]:
        problemas.append("La antigüedad del producto supera el mes.")
    return problemas
