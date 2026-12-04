"""Analisis automatico del canario: compara sus metricas con las de la version estable.

Lee /metrics de cada pod a traves del proxy del API server de Kubernetes (sin port-forward)
y decide con criterios fijos. Sale con codigo 1 si el canario no los cumple.
"""

import json
import subprocess
import sys
from collections import defaultdict

from prometheus_client.parser import text_string_to_metric_families

ERRORES_MAXIMOS = 0.02  # 2 % de respuestas 5xx
P95_MAXIMO_S = 0.25  # 250 ms
MINIMO_PETICIONES = 30
RUTAS_INTERNAS = {"/metrics", "/salud", "/listo"}


def kubectl(*args: str) -> str:
    return subprocess.run(
        ["kubectl", "-n", "tienda", *args], check=True, capture_output=True, text=True
    ).stdout


def pods(pista: str) -> list[str]:
    datos = json.loads(kubectl("get", "pods", "-l", f"app=tienda,pista={pista}", "-o", "json"))
    return [p["metadata"]["name"] for p in datos["items"] if p["status"].get("phase") == "Running"]


def metricas_de(pista: str) -> dict:
    total, errores = 0.0, 0.0
    cubetas: dict[float, float] = defaultdict(float)
    for pod in pods(pista):
        texto = kubectl("get", "--raw", f"/api/v1/namespaces/tienda/pods/{pod}:8000/proxy/metrics")
        for familia in text_string_to_metric_families(texto):
            for m in familia.samples:
                if m.labels.get("ruta") in RUTAS_INTERNAS:
                    continue
                if m.name == "tienda_http_peticiones_total":
                    total += m.value
                    if m.labels["codigo"].startswith("5"):
                        errores += m.value
                elif m.name == "tienda_http_duracion_segundos_bucket":
                    cubetas[float(m.labels["le"])] += m.value
    return {"peticiones": total, "errores": errores, "p95": percentil(cubetas, 0.95)}


def percentil(cubetas: dict[float, float], q: float) -> float:
    limites = sorted(cubetas)
    if not limites or cubetas[limites[-1]] == 0:
        return 0.0
    objetivo = q * cubetas[limites[-1]]
    anterior_limite, anterior_cuenta = 0.0, 0.0
    for limite in limites:
        cuenta = cubetas[limite]
        if cuenta >= objetivo:
            if limite == float("inf"):
                return anterior_limite
            fraccion = (objetivo - anterior_cuenta) / max(cuenta - anterior_cuenta, 1e-9)
            return anterior_limite + (limite - anterior_limite) * fraccion
        anterior_limite, anterior_cuenta = limite, cuenta
    return anterior_limite


def main() -> int:
    print("\nAnalisis del canario (metricas leidas de /metrics de cada pod)")
    print(f"{'pista':<10}{'peticiones':>12}{'errores 5xx':>13}{'tasa error':>12}{'p95 (ms)':>10}")
    resultado = {}
    for pista in ("estable", "canario"):
        m = metricas_de(pista)
        tasa = m["errores"] / m["peticiones"] if m["peticiones"] else 0.0
        resultado[pista] = (m, tasa)
        print(
            f"{pista:<10}{m['peticiones']:>12.0f}{m['errores']:>13.0f}"
            f"{tasa:>12.2%}{m['p95'] * 1000:>10.1f}"
        )

    canario, tasa = resultado["canario"]
    fallas = []
    if canario["peticiones"] < MINIMO_PETICIONES:
        fallas.append(f"muy pocas peticiones al canario ({canario['peticiones']:.0f})")
    if tasa > ERRORES_MAXIMOS:
        fallas.append(f"tasa de error {tasa:.2%} > {ERRORES_MAXIMOS:.0%}")
    if canario["p95"] > P95_MAXIMO_S:
        fallas.append(f"p95 {canario['p95'] * 1000:.0f} ms > {P95_MAXIMO_S * 1000:.0f} ms")

    if fallas:
        print("Veredicto: NO PASA -> " + "; ".join(fallas))
        return 1
    print(
        f"Veredicto: PASA (errores <= {ERRORES_MAXIMOS:.0%} y p95 <= {P95_MAXIMO_S * 1000:.0f} ms)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
