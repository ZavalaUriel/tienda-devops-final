"""Pruebas de integracion: rutas HTTP + reglas de negocio + SQLite, juntas en un proceso."""

import pytest

pytestmark = pytest.mark.integracion


def test_listar_productos_sembrados(cliente):
    respuesta = cliente.get("/productos")
    assert respuesta.status_code == 200
    assert len(respuesta.json()) == 4


def test_crear_y_leer_producto(cliente):
    creado = cliente.post("/productos", json={"nombre": "Webcam", "precio": 450, "stock": 3})
    assert creado.status_code == 201
    producto_id = creado.json()["id"]

    leido = cliente.get(f"/productos/{producto_id}")
    assert leido.status_code == 200
    assert leido.json()["nombre"] == "Webcam"


def test_producto_duplicado(cliente):
    datos = {"nombre": "Audifonos", "precio": 1, "stock": 1}
    assert cliente.post("/productos", json=datos).status_code == 409


def test_producto_inexistente(cliente):
    assert cliente.get("/productos/999").status_code == 404


def test_validacion_de_entrada(cliente):
    respuesta = cliente.post("/productos", json={"nombre": "X", "precio": -1, "stock": 1})
    assert respuesta.status_code == 422


def test_precio_por_http(cliente):
    respuesta = cliente.get("/precio", params={"precio": 200, "descuento": 25})
    assert respuesta.json()["total_con_iva"] == 174.0


def test_sondas_de_kubernetes(cliente):
    assert cliente.get("/salud").json() == {"estado": "ok"}
    assert cliente.get("/listo").json() == {"estado": "listo"}


def test_metricas_cuentan_peticiones(cliente):
    cliente.get("/productos")
    texto = cliente.get("/metrics").text
    assert "tienda_http_peticiones_total" in texto
    assert 'ruta="/productos"' in texto
    assert "tienda_info" in texto


def test_precio_de_producto_con_cupon(cliente):
    datos = cliente.get("/productos/1/precio", params={"cupon": "UTL20"}).json()
    assert datos["producto"] == "Teclado mecanico"
    assert datos["subtotal"] == 719.2
    assert datos["total_con_iva"] == 834.27


def test_precio_de_producto_cupon_invalido(cliente):
    respuesta = cliente.get("/productos/1/precio", params={"cupon": "GRATIS100"})
    assert respuesta.status_code == 400
