"""Cliente HTTP del API de predicción y manejo de errores.

Esta capa no dibuja nada: devuelve datos o lanza ``ErrorAPI`` con un
mensaje claro en español.
"""

from __future__ import annotations

from datetime import datetime
import math

import numpy as np
import requests

from core.config import API_URL, CODIGO_NA, TIMEOUT_SEG


class ErrorAPI(Exception):
    """Error al llamar al API, con un tipo y un mensaje para el usuario.

    Args:
        tipo: ``conexion``, ``timeout``, ``rechazo`` o ``servidor``.
        mensaje: Texto en español para mostrar en la interfaz.
    """

    def __init__(self, tipo: str, mensaje: str) -> None:
        super().__init__(mensaje)
        self.tipo = tipo
        self.mensaje = mensaje


def a_json(valor: object) -> object:
    """Convierte tipos de numpy/pandas y el código ``NA`` a JSON.

    Args:
        valor: Valor del formulario.

    Returns:
        ``int``, ``float`` o ``None`` de Python.
    """
    if valor is None or valor == CODIGO_NA:
        return None
    if isinstance(valor, (np.integer,)):
        return int(valor)
    if isinstance(valor, (np.floating, float)):
        return None if math.isnan(float(valor)) else float(valor)
    return valor


def fila_json(fila: dict) -> dict:
    """Aplica :func:`a_json` a todas las columnas de una fila."""
    return {k: a_json(v) for k, v in fila.items()}


def formato_fecha(timestamp: str) -> str:
    """Convierte ``YYYY-MM-DD HH:MM:SS`` a ``dd/mm/aaaa - HH:mm:ss``."""
    fecha = datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")
    return fecha.strftime("%d/%m/%Y - %H:%M:%S")


def _detalle_422(respuesta: requests.Response) -> str:
    """Resume el ``detail`` de un error 422 del API."""
    try:
        detalle = respuesta.json().get("detail", [])
    except ValueError:
        return respuesta.text
    if isinstance(detalle, list):
        return "; ".join(f"{d.get('columna')}: {d.get('mensaje')}"
                         for d in detalle)
    return str(detalle)


def _llamar(metodo: str, ruta: str, cuerpo: object = None) -> object:
    """Hace la petición y traduce los errores a :class:`ErrorAPI`."""
    url = f"{API_URL}{ruta}"
    try:
        r = requests.request(metodo, url, json=cuerpo, timeout=TIMEOUT_SEG)
    except requests.exceptions.ConnectionError as exc:
        raise ErrorAPI(
            "conexion",
            f"No se pudo conectar con el API en {API_URL}. Verifica que "
            "esté corriendo (uvicorn app.main:app).") from exc
    except requests.exceptions.Timeout as exc:
        raise ErrorAPI(
            "timeout",
            f"El API tardó más de {TIMEOUT_SEG:.0f} segundos en "
            "responder. Intenta de nuevo en un momento.") from exc
    if r.status_code == 422:
        raise ErrorAPI("rechazo",
                       "El API rechazó los datos: " + _detalle_422(r))
    if r.status_code >= 500:
        raise ErrorAPI("servidor",
                       f"El API respondió con error {r.status_code}: "
                       f"{r.text[:200]}")
    r.raise_for_status()
    return r.json()


def salud() -> dict:
    """Consulta ``/health``.

    Returns:
        Estado del API y del modelo.
    """
    return _llamar("GET", "/health")


def predecir_uno(fila: dict) -> dict:
    """Llama a ``/predict_one_row``.

    Args:
        fila: Las 24 variables del modelo.

    Returns:
        ``uuid``, ``item_cnt_month`` y ``timestamp``.
    """
    return _llamar("POST", "/predict_one_row", fila_json(fila))


def predecir_varios(filas: list[dict]) -> list[dict]:
    """Llama a ``/predict_multiple_rows``.

    Args:
        filas: Lista de filas (de 1 a 1,000).

    Returns:
        Un resultado por fila, en el mismo orden.
    """
    return _llamar("POST", "/predict_multiple_rows",
                   [fila_json(f) for f in filas])
