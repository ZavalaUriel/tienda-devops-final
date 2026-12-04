"""Los tres pilares del monitoreo: metricas (Prometheus), registros (JSON) y trazas (OTel)."""

import json
import logging
import os
import sys
import time
from datetime import UTC, datetime

from fastapi import FastAPI, Request, Response
from opentelemetry import trace
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

# --- Metricas -------------------------------------------------------------

PETICIONES = Counter(
    "tienda_http_peticiones_total",
    "Peticiones HTTP atendidas",
    ["metodo", "ruta", "codigo", "version"],
)
LATENCIA = Histogram(
    "tienda_http_duracion_segundos",
    "Tiempo de respuesta de cada peticion",
    ["metodo", "ruta", "version"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5),
)
INFO = Gauge("tienda_info", "Version de la API que corre en este proceso", ["version"])

# Rutas de infraestructura: no cuentan para la tasa de errores ni se registran en el log.
RUTAS_INTERNAS = {"/metrics", "/salud", "/listo"}


def respuesta_metricas() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


# --- Registros --------------------------------------------------------------


class FormatoJSON(logging.Formatter):
    """Una linea JSON por evento, con el trace_id para saltar del log a la traza."""

    def __init__(self, version: str):
        super().__init__()
        self.version = version

    def format(self, record: logging.LogRecord) -> str:
        datos = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "nivel": record.levelname,
            "mensaje": record.getMessage(),
            "servicio": "tienda-api",
            "version": self.version,
            "pod": os.getenv("HOSTNAME", "local"),
        }
        contexto = trace.get_current_span().get_span_context()
        if contexto.is_valid:
            datos["trace_id"] = format(contexto.trace_id, "032x")
            datos["span_id"] = format(contexto.span_id, "016x")
        datos.update(getattr(record, "datos", {}))
        if record.exc_info:
            datos["error"] = self.formatException(record.exc_info)
        return json.dumps(datos, ensure_ascii=False)


def configurar_logs(version: str) -> logging.Logger:
    logger = logging.getLogger("tienda")
    if not logger.handlers:
        manejador = logging.StreamHandler(sys.stdout)
        manejador.setFormatter(FormatoJSON(version))
        logger.addHandler(manejador)
        logger.setLevel(os.getenv("NIVEL_LOG", "INFO"))
        logger.propagate = False
    return logger


# --- Trazas -----------------------------------------------------------------


def configurar_trazas(app: FastAPI, version: str) -> None:
    """Exporta trazas por OTLP solo si hay un colector configurado (Jaeger en Kubernetes)."""
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

    if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        recurso = Resource.create(
            {
                "service.name": "tienda-api",
                "service.version": version,
                "deployment.environment": os.getenv("AMBIENTE", "local"),
                "pista": os.getenv("PISTA", "estable"),
            }
        )
        proveedor = TracerProvider(resource=recurso)
        proveedor.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
        trace.set_tracer_provider(proveedor)

    FastAPIInstrumentor.instrument_app(app, excluded_urls="metrics,salud,listo")


# --- Middleware que junta todo ----------------------------------------------


def instalar_middleware(app: FastAPI, version: str, logger: logging.Logger) -> None:
    INFO.labels(version=version).set(1)

    @app.middleware("http")
    async def medir(request: Request, call_next):
        inicio = time.perf_counter()
        codigo = 500
        try:
            respuesta = await call_next(request)
            codigo = respuesta.status_code
            respuesta.headers["X-Version"] = version
            return respuesta
        finally:
            duracion = time.perf_counter() - inicio
            ruta_obj = request.scope.get("route")
            ruta = getattr(ruta_obj, "path", "sin_ruta")
            PETICIONES.labels(request.method, ruta, str(codigo), version).inc()
            LATENCIA.labels(request.method, ruta, version).observe(duracion)
            if ruta not in RUTAS_INTERNAS:
                nivel = logging.ERROR if codigo >= 500 else logging.INFO
                logger.log(
                    nivel,
                    "peticion atendida",
                    extra={
                        "datos": {
                            "metodo": request.method,
                            "ruta": ruta,
                            "url": str(request.url.path),
                            "codigo": codigo,
                            "duracion_ms": round(duracion * 1000, 2),
                        }
                    },
                )
