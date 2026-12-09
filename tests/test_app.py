"""Pruebas de la web app con ``streamlit.testing`` y del cálculo de lags.

Las pruebas de predicción necesitan el API corriendo en ``SALES_API_URL``;
si no responde, se omiten.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from core.config import BASE_DIR, DATA_DIR
from services import api, validacion
from services.data import calcular_variables

TIEMPO = 120
APP = str(BASE_DIR / "app.py")


def _api_arriba() -> bool:
    """Indica si el API responde."""
    try:
        api.salud()
    except api.ErrorAPI:
        return False
    return True


def test_lags_iguales_al_pipeline() -> None:
    """Las 24 variables coinciden con las que calculó el pipeline."""
    ref = pd.read_parquet(DATA_DIR / "validacion_features.parquet")
    for _, fila in ref.iterrows():
        calc = calcular_variables(int(fila.shop_id), int(fila.item_id),
                                  int(fila.date_block_num))
        for col in ref.columns:
            if pd.isna(fila[col]):
                assert calc[col] is None, col
            else:
                assert np.isclose(float(fila[col]), float(calc[col]),
                                  rtol=1e-4), col


def test_valores_calculados_son_coherentes() -> None:
    """Las variables calculadas pasan las reglas de coherencia."""
    ref = pd.read_parquet(DATA_DIR / "validacion_features.parquet")
    for _, fila in ref.head(50).iterrows():
        calc = calcular_variables(int(fila.shop_id), int(fila.item_id),
                                  int(fila.date_block_num))
        assert validacion.revisar(calc) == []


def test_revisar_detecta_incoherencias() -> None:
    """Un lag del par mayor que el del producto se rechaza."""
    fila = calcular_variables(31, 3928, 34)
    fila["cnt_lag_1"] = fila["item_cnt_lag_1"] + 1
    assert any("cnt_lag_1" in p for p in validacion.revisar(fila))


def test_dashboard_sin_errores() -> None:
    """El dashboard carga sin excepciones y sin depender del API."""
    at = AppTest.from_file(APP, default_timeout=TIEMPO).run()
    assert not at.exception
    assert len(at.metric) == 4


def test_vista_prediccion_sin_errores() -> None:
    """La vista de predicción carga sus dos pestañas."""
    at = AppTest.from_file(APP, default_timeout=TIEMPO)
    at.session_state["vista"] = "prediccion"
    at.run()
    assert not at.exception
    assert len(at.tabs) == 2


@pytest.mark.skipif(not _api_arriba(), reason="API no disponible")
def test_prediccion_con_api() -> None:
    """Una y varias filas calculadas se predicen sin error."""
    filas = [calcular_variables(31, 3928, 34),
             calcular_variables(5, 5037, 34)]
    uno = api.predecir_uno(filas[0])
    assert 0 <= uno["item_cnt_month"] <= 20
    varios = api.predecir_varios(filas)
    assert [r["error"] for r in varios] == [None, None]


def test_error_de_conexion(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sin API se lanza un error de conexión con mensaje en español."""
    monkeypatch.setattr(api, "API_URL", "http://127.0.0.1:9")
    with pytest.raises(api.ErrorAPI) as error:
        api.salud()
    assert error.value.tipo == "conexion"
    assert "No se pudo conectar" in error.value.mensaje


@pytest.mark.skipif(not _api_arriba(), reason="API no disponible")
def test_boton_predecir_abre_modal() -> None:
    """Los botones Predecir llaman al API y no dejan errores."""
    at = AppTest.from_file(APP, default_timeout=TIEMPO)
    at.session_state["vista"] = "prediccion"
    at.run()
    botones = [b for b in at.button if b.label.startswith("Predecir")]
    assert [b.label for b in botones] == ["Predecir", "Predecir 1 par"]
    for etiqueta in ("Predecir", "Predecir 1 par"):
        next(b for b in at.button if b.label == etiqueta).click().run()
        assert not at.exception
        assert not at.error
