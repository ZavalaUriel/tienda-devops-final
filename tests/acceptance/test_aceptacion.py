"""Pruebas de aceptacion: escenarios de negocio en Gherkin, ejecutados contra el contenedor."""

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

pytestmark = pytest.mark.aceptacion

scenarios("compras.feature")


@pytest.fixture
def contexto():
    return {}


@given(parsers.parse("que un artículo cuesta {precio:d} pesos"))
def articulo(contexto, precio):
    contexto["precio"] = precio


@when(parsers.parse("pido el precio con {descuento:d} por ciento de descuento"))
def pedir_precio(api, contexto, descuento):
    contexto["respuesta"] = api.get(
        "/precio", params={"precio": contexto["precio"], "descuento": descuento}
    )


@when("consulto el catálogo de productos")
def consultar_catalogo(api, contexto):
    contexto["respuesta"] = api.get("/productos")


@then("la respuesta es exitosa")
def exitosa(contexto):
    assert contexto["respuesta"].status_code == 200


@then(parsers.parse("el total con IVA es {total:f} pesos"))
def total_con_iva(contexto, total):
    assert contexto["respuesta"].json()["total_con_iva"] == total


@then(parsers.parse('la tienda rechaza la petición con el mensaje "{mensaje}"'))
def rechazo(contexto, mensaje):
    assert contexto["respuesta"].status_code == 400
    assert contexto["respuesta"].json()["detail"] == mensaje


@then(parsers.parse("veo al menos {cantidad:d} productos"))
def al_menos(contexto, cantidad):
    assert len(contexto["respuesta"].json()) >= cantidad


@then("cada producto tiene nombre, precio y stock")
def campos(contexto):
    for producto in contexto["respuesta"].json():
        assert {"nombre", "precio", "stock"} <= producto.keys()


@when(parsers.parse('consulto el precio del producto {producto_id:d} con el cupón "{cupon}"'))
def precio_con_cupon(api, contexto, producto_id, cupon):
    contexto["respuesta"] = api.get(f"/productos/{producto_id}/precio", params={"cupon": cupon})
