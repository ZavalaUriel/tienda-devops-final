"""Pruebas de regresion: cada una fija un bug que ya se corrigio para que no regrese.

BUG-1  /precio aceptaba descuentos mayores a 100 y devolvia precios negativos.
BUG-2  /precio aceptaba precios negativos.
BUG-3  El IVA se calculaba antes del descuento (total incorrecto).
BUG-4  /productos/abc respondia 500 en lugar de 422.
BUG-5  Crear un producto con nombre repetido respondia 500 (error de SQLite) en lugar de 409.
"""

import pytest

pytestmark = pytest.mark.regresion


def test_bug1_descuento_mayor_a_100(cliente):
    respuesta = cliente.get("/precio", params={"precio": 200, "descuento": 150})
    assert respuesta.status_code == 400
    assert respuesta.json()["detail"] == "Descuento invalido"


def test_bug2_precio_negativo(cliente):
    respuesta = cliente.get("/precio", params={"precio": -10})
    assert respuesta.status_code == 400
    assert respuesta.json()["detail"] == "Precio invalido"


def test_bug3_iva_despues_del_descuento(cliente):
    # 333.33 con 33 % = 223.33 de subtotal; el IVA va sobre ese subtotal: 259.06.
    datos = cliente.get("/precio", params={"precio": 333.33, "descuento": 33}).json()
    assert datos["subtotal"] == 223.33
    assert datos["total_con_iva"] == 259.06


def test_bug4_id_no_numerico(cliente):
    assert cliente.get("/productos/abc").status_code == 422


def test_bug5_nombre_repetido(cliente):
    datos = {"nombre": "Teclado mecanico", "precio": 10, "stock": 1}
    assert cliente.post("/productos", json=datos).status_code == 409
