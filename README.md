# Tienda DevOps: proyecto final

Proyecto final de **Gestión del Proceso de Desarrollo de Software** (IDGS1003, Universidad
Tecnológica de León). Es una API de una tienda hecha con FastAPI. Tiene pruebas automatizadas,
integración y entrega continuas con GitHub Actions, despliegue continuo en Kubernetes con
**lanzamiento canario**, y monitoreo con métricas, registros y trazas.

**Equipo:** Galván Rodríguez Adrianna Michelle · Gómez Deanda Jonathan Brandon ·
Muñoz Olivares José Osvaldo · Ruiz González Melchor · Vargas Núñez Paulina Angélica ·
Zavala Zavala José Luis Uriel

## El proceso

| Etapa | Dónde | Qué hace |
|---|---|---|
| **CI** (integración continua) | `ci.yml`, cada push y PR | Análisis estático, pruebas unitarias, de integración con cobertura, de regresión, imagen Docker con escaneo Trivy, y pruebas de sistema, aceptación y rendimiento contra el contenedor |
| **Entrega continua** | `ci.yml`, solo en `main` | Publica la imagen en GHCR (`sha-<commit>`, `main`) y la despliega sola en *staging* (Kubernetes) con pruebas de humo. Queda lista para producción |
| **Versionado** | `release.yml` (botón) | Calcula la versión semántica, etiqueta la **misma** imagen ya probada (`X.Y.Z`, `X.Y`, `latest`) y crea el GitHub Release |
| **Despliegue continuo** | `release.yml` | Sin intervención humana: lanzamiento canario 10 % → 50 % → 100 % con análisis automático de métricas y *rollback* si falla |

## Pruebas

| Tipo | Carpeta | Herramienta |
|---|---|---|
| Código estático | — | Ruff, Bandit, Hadolint, Trivy |
| Unitarias | `tests/unit` | pytest |
| Integración | `tests/integration` | pytest + TestClient + SQLite real |
| Regresión | `tests/regression` | pytest (un test por bug ya corregido) |
| Sistema | `tests/system` | pytest + httpx contra el contenedor |
| Aceptación | `tests/acceptance` | pytest-bdd (Gherkin en español) |
| Rendimiento | `tests/performance` | Locust (errores < 1 %, p95 < 300 ms) |

```bash
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest tests/unit tests/integration tests/regression --cov
docker build -t tienda-api:local . && docker run -d -p 8000:8000 tienda-api:local
BASE_URL=http://localhost:8000 .venv/bin/pytest tests/system tests/acceptance
.venv/bin/locust -f tests/performance/locustfile.py --headless -u 50 -r 10 -t 45s --host http://localhost:8000
```

## Lanzamiento canario en local (kind)

```bash
kind create cluster --config k8s/kind-config.yml
scripts/monitoreo.sh                                   # Prometheus, Grafana y Jaeger
scripts/desplegar.sh estable ghcr.io/zavalauriel/tienda-devops-final:1.0.0 1.0.0 9
PY=.venv/bin/python scripts/canario.sh ghcr.io/zavalauriel/tienda-devops-final:1.1.0 1.1.0
```

Para ver el *rollback* automático, se lanza un canario que falla a propósito:
`TASA_FALLAS_CANARIO=0.3 scripts/canario.sh <imagen> <version>`.

| Servicio | URL local |
|---|---|
| API | http://localhost:18080 |
| Prometheus | http://localhost:19090 |
| Grafana (tablero «Tienda API - Lanzamiento canario») | http://localhost:13000 |
| Jaeger | http://localhost:16686 |

## Monitoreo

- **Métricas:** `/metrics` en formato Prometheus (`tienda_http_peticiones_total`,
  `tienda_http_duracion_segundos`, `tienda_info`), separadas por versión y pista.
- **Registros:** una línea JSON por petición, con versión, pod, ruta, código, duración y `trace_id`.
- **Trazas:** OpenTelemetry → Jaeger, con *spans* propios para el cálculo del precio y la base de datos.
