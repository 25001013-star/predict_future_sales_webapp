"""Configuración de la web app: rutas, URL del API, menú y nombres."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR: Path = Path(__file__).resolve().parents[1]
DATA_DIR: Path = BASE_DIR / "data"

# URL del API: variable de entorno SALES_API_URL o valor por defecto.
API_URL: str = os.environ.get("SALES_API_URL", "http://127.0.0.1:8000")
TIMEOUT_SEG: float = 15.0

TITULO_APP: str = "Ventas 1C · Pronóstico"
MES_TEST: int = 34
MAX_PARES: int = 8
MAX_LAG_PAR: float = 20.0

# Pares de ejemplo (tienda, producto) de test.csv, con predicciones
# variadas, para iniciar los formularios. El primero es el típico.
PARES_DEMO: list[tuple[int, int]] = [
    (31, 3928),   # InFAMOUS: Second Son (PS4), ~3 unidades
    (31, 5822),   # Tarjeta PlayStation Store, tope de 20
    (31, 2322),   # Call of Duty: Black Ops III (PS3)
    (25, 3928),   # el mismo juego en otra tienda de Moscú
    (5, 5037),    # ejemplo del README del API (~0.5)
    (31, 16844),  # producto de regalo
    (42, 3444),   # Far Cry 4 (PS3) en San Petersburgo
    (28, 20615),  # figura de Minecraft
]

# Menú de la barra lateral: llave -> (ícono, nombre, frase descriptiva)
MENU: dict[str, tuple[str, str, str]] = {
    "dashboard": (
        ":material/insights:",
        "Dashboard",
        "Analítica de las ventas históricas por tienda, categoría y mes.",
    ),
    "prediccion": (
        ":material/online_prediction:",
        "Predicción",
        "Estima las ventas del mes con el API, para uno o varios pares "
        "tienda-producto.",
    ),
}

MESES_ES: list[str] = [
    "Ene", "Feb", "Mar", "Abr", "May", "Jun",
    "Jul", "Ago", "Sep", "Oct", "Nov", "Dic",
]
MESES_LARGOS_ES: list[str] = [
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
    "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
]

# Nombres en español de las columnas para negocio.
COLUMNAS_ES: dict[str, str] = {
    "date_block_num": "Mes (n.º)",
    "mes": "Mes",
    "shop_id": "ID tienda",
    "tienda": "Tienda",
    "item_id": "ID producto",
    "producto": "Producto",
    "item_category_id": "ID categoría",
    "categoria": "Categoría",
    "grupo": "Grupo",
    "unidades": "Unidades vendidas",
    "ingresos": "Ingresos (₽)",
    "precio": "Precio promedio (₽)",
}

# Etiquetas de las 24 variables de entrada del modelo (formularios).
ETIQUETAS: dict[str, str] = {
    "date_block_num": "Mes a predecir",
    "shop_id": "Tienda",
    "item_id": "Producto",
    "item_category_id": "Categoría",
    "cnt_lag_1": "Ventas del par hace 1 mes",
    "cnt_lag_2": "Ventas del par hace 2 meses",
    "cnt_lag_3": "Ventas del par hace 3 meses",
    "cnt_lag_6": "Ventas del par hace 6 meses",
    "cnt_lag_12": "Ventas del par hace 12 meses",
    "item_cnt_lag_1": "Ventas del producto hace 1 mes",
    "item_cnt_lag_2": "Ventas del producto hace 2 meses",
    "item_cnt_lag_3": "Ventas del producto hace 3 meses",
    "item_cnt_lag_6": "Ventas del producto hace 6 meses",
    "item_cnt_lag_12": "Ventas del producto hace 12 meses",
    "shop_cnt_lag_1": "Ventas de la tienda hace 1 mes",
    "shop_cnt_lag_12": "Ventas de la tienda hace 12 meses",
    "cat_cnt_lag_1": "Ventas de la categoría hace 1 mes",
    "shop_cat_cnt_lag_1": "Ventas de la categoría en la tienda, 1 mes",
    "shop_cat_cnt_lag_12": "Ventas de la categoría en la tienda, 12 m.",
    "item_price_last": "Último precio conocido (₽)",
    "item_age": "Meses desde la 1.ª venta del producto",
    "pair_age": "Meses desde la 1.ª venta del par",
    "month": "Mes del año",
    "days_in_month": "Días del mes",
}

# Secciones plegables del formulario: (título, variables)
SECCIONES: list[tuple[str, list[str]]] = [
    ("Tienda y producto", ["shop_id", "item_id", "item_category_id"]),
    ("Mes a predecir", ["date_block_num", "month", "days_in_month"]),
    # El producto va antes que el par: el lag del par se limita con el
    # del producto (coherencia).
    ("Historial del producto (todas las tiendas)", [
        "item_cnt_lag_1", "item_cnt_lag_2", "item_cnt_lag_3",
        "item_cnt_lag_6", "item_cnt_lag_12"]),
    ("Historial de ventas del par tienda-producto", [
        "cnt_lag_1", "cnt_lag_2", "cnt_lag_3", "cnt_lag_6", "cnt_lag_12"]),
    ("Historial de la tienda y la categoría", [
        "shop_cnt_lag_1", "shop_cnt_lag_12", "cat_cnt_lag_1",
        "shop_cat_cnt_lag_1", "shop_cat_cnt_lag_12"]),
    ("Precio y antigüedad", ["item_price_last", "item_age", "pair_age"]),
]
COLUMNAS_MODELO: list[str] = [v for _, vs in SECCIONES for v in vs]
# Variables que pueden no existir (producto o par nuevo): "No disponible".
OPCIONALES: list[str] = ["item_price_last", "item_age", "pair_age"]
CODIGO_NA: str = "NA"

# Paleta vintage sobria (debe coincidir con .streamlit/config.toml).
PALETA: dict[str, dict[str, object]] = {
    "light": {
        "principal": "#9C4A2F",
        "texto": "#3B2F2A",
        "secuencial": ["#F4EDE0", "#E6CFA9", "#D4A373", "#B5683F",
                       "#8A3B24", "#4E2418"],
    },
    "dark": {
        "principal": "#D08A5B",
        "texto": "#EDE3D1",
        "secuencial": ["#231D19", "#4A3426", "#7A4B2E", "#B0693E",
                       "#D99A5E", "#F2D3A0"],
    },
}
