"""Pruebas unitarias: reglas de precio aisladas, sin HTTP ni base de datos."""

import pytest

from app import precios

pytestmark = pytest.mark.unitaria


@pytest.mark.parametrize(
    ("precio", "descuento", "esperado"),
    [(200, 25, 150), (80, 0, 80), (100, 100, 0), (0, 50, 0)],
)
def test_calcular_precio(precio, descuento, esperado):
    assert precios.calcular_precio(precio, descuento) == esperado


@pytest.mark.parametrize("descuento", [-1, 100.01, 150])
def test_descuento_fuera_de_rango(descuento):
    with pytest.raises(ValueError, match="Descuento invalido"):
        precios.calcular_precio(100, descuento)


def test_precio_negativo():
    with pytest.raises(ValueError, match="Precio invalido"):
        precios.calcular_precio(-5, 0)


def test_calcular_iva():
    assert precios.calcular_iva(100) == pytest.approx(116)


def test_total_redondea_a_dos_decimales():
    resultado = precios.total(99.99, 15)
    assert resultado["subtotal"] == 84.99
    assert resultado["total_con_iva"] == 98.59


@pytest.mark.parametrize(
    ("cupon", "esperado"),
    [(None, 0), ("", 0), ("BIENVENIDA10", 10), (" utl20 ", 20)],
)
def test_descuento_de_cupon(cupon, esperado):
    assert precios.descuento_de_cupon(cupon) == esperado


def test_cupon_invalido():
    with pytest.raises(ValueError, match="Cupon invalido"):
        precios.descuento_de_cupon("GRATIS100")
