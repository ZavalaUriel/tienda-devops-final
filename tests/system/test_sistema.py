"""Pruebas de sistema: caja negra contra el contenedor, como lo veria un cliente real."""

import pytest

pytestmark = pytest.mark.sistema


def test_contenedor_responde(api):
    datos = api.get("/").json()
    assert datos["mensaje"] == "API de la tienda"
    assert datos["version"]


def test_sondas(api):
    assert api.get("/salud").status_code == 200
    assert api.get("/listo").status_code == 200


def test_flujo_completo_de_inventario(api):
    nuevo = {"nombre": "Producto de sistema", "precio": 100, "stock": 2}
    creado = api.post("/productos", json=nuevo)
    assert creado.status_code in (201, 409)
    nombres = [p["nombre"] for p in api.get("/productos").json()]
    assert "Producto de sistema" in nombres


def test_metricas_expuestas_para_prometheus(api):
    respuesta = api.get("/metrics")
    assert respuesta.status_code == 200
    assert "text/plain" in respuesta.headers["content-type"]
    assert "tienda_http_duracion_segundos_bucket" in respuesta.text


def test_documentacion_openapi(api):
    assert api.get("/openapi.json").json()["info"]["title"] == "API Tienda DevOps"


def test_error_controlado(api):
    assert api.get("/precio", params={"precio": 1, "descuento": 500}).status_code == 400
