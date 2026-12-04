"""API de la tienda: proyecto final de Gestion del Proceso de Desarrollo de Software."""

import os
import random
import socket
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from opentelemetry import trace
from pydantic import BaseModel, Field

from app import precios
from app.db import Repositorio
from app.observabilidad import (
    RUTAS_INTERNAS,
    configurar_logs,
    configurar_trazas,
    instalar_middleware,
    respuesta_metricas,
)

# La imagen se construye una sola vez; la version llega por variable de entorno al desplegar.
VERSION = os.getenv("APP_VERSION", "0.0.0-dev")
# Solo para demostrar el rollback automatico del canario: fraccion de peticiones que fallan.
TASA_FALLAS = float(os.getenv("TASA_FALLAS", "0"))

logger = configurar_logs(VERSION)
tracer = trace.get_tracer("tienda-api")
repositorio = Repositorio(os.getenv("DB_PATH", ":memory:"))


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    repositorio.sembrar()
    logger.info("API iniciada", extra={"datos": {"tasa_fallas": TASA_FALLAS}})
    yield
    logger.info("API detenida")


app = FastAPI(title="API Tienda DevOps", version=VERSION, lifespan=ciclo_de_vida)


# Se registra primero para quedar por dentro del middleware de metricas y que sus 500 se cuenten.
@app.middleware("http")
async def falla_simulada(request, call_next):
    if TASA_FALLAS and request.url.path not in RUTAS_INTERNAS:
        if random.random() < TASA_FALLAS:  # noqa: S311  # nosec B311
            return JSONResponse({"detail": "Falla simulada"}, status_code=500)
    return await call_next(request)


instalar_middleware(app, VERSION, logger)
configurar_trazas(app, VERSION)


class ProductoNuevo(BaseModel):
    nombre: str = Field(min_length=2, max_length=80)
    precio: float = Field(ge=0)
    stock: int = Field(ge=0)


@app.get("/")
def inicio():
    return {
        "mensaje": "API de la tienda",
        "version": VERSION,
        "pista": os.getenv("PISTA", "estable"),
        "pod": socket.gethostname(),
    }


@app.get("/salud")
def salud():
    return {"estado": "ok"}


@app.get("/listo")
def listo():
    if not repositorio.esta_viva():
        raise HTTPException(status_code=503, detail="Base de datos no disponible")
    return {"estado": "listo"}


@app.get("/metrics", include_in_schema=False)
def metricas():
    return respuesta_metricas()


@app.get("/precio")
def precio(precio: float, descuento: float = 0):
    with tracer.start_as_current_span("calcular_total") as span:
        span.set_attribute("precio", precio)
        span.set_attribute("descuento", descuento)
        try:
            return precios.total(precio, descuento)
        except ValueError as error:
            span.set_attribute("error.motivo", str(error))
            raise HTTPException(status_code=400, detail=str(error)) from error


@app.get("/productos")
def listar_productos():
    with tracer.start_as_current_span("db.listar_productos"):
        return repositorio.listar()


@app.get("/productos/{producto_id}")
def obtener_producto(producto_id: int):
    with tracer.start_as_current_span("db.obtener_producto"):
        producto = repositorio.obtener(producto_id)
    if producto is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return producto


@app.get("/productos/{producto_id}/precio")
def precio_de_producto(producto_id: int, cupon: str | None = None):
    """v1.1.0: precio final de un producto del catalogo, con cupon opcional."""
    producto = obtener_producto(producto_id)
    with tracer.start_as_current_span("aplicar_cupon") as span:
        span.set_attribute("cupon", cupon or "")
        try:
            descuento = precios.descuento_de_cupon(cupon)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
    with tracer.start_as_current_span("calcular_total"):
        resultado = precios.total(producto["precio"], descuento)
    return {"producto": producto["nombre"], "cupon": cupon, **resultado}


@app.post("/productos", status_code=201)
def crear_producto(producto: ProductoNuevo):
    if any(p["nombre"] == producto.nombre for p in repositorio.listar()):
        raise HTTPException(status_code=409, detail="El producto ya existe")
    with tracer.start_as_current_span("db.crear_producto"):
        return repositorio.crear(producto.nombre, producto.precio, producto.stock)
