"""Pruebas unitarias del formato de los registros."""

import json
import logging

import pytest

from app.observabilidad import FormatoJSON

pytestmark = pytest.mark.unitaria


def test_log_es_una_linea_json_con_version():
    registro = logging.LogRecord("tienda", logging.INFO, __file__, 1, "hola", None, None)
    registro.datos = {"ruta": "/precio", "codigo": 200}
    linea = FormatoJSON("9.9.9").format(registro)
    datos = json.loads(linea)
    assert datos["mensaje"] == "hola"
    assert datos["version"] == "9.9.9"
    assert datos["ruta"] == "/precio"
    assert datos["nivel"] == "INFO"
