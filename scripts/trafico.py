"""Genera trafico contra el Service y cuenta a que version respondio cada peticion.

Cada peticion abre una conexion nueva para que Kubernetes la reparta entre todos los pods.
Uso: python scripts/trafico.py <url> <peticiones>
"""

import random
import sys
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor


def una_peticion(url: str) -> tuple[str, int]:
    ruta = random.choice(["/", "/precio?precio=250&descuento=10", "/productos", "/productos/2"])
    try:
        with urllib.request.urlopen(url + ruta, timeout=5) as respuesta:
            return respuesta.headers.get("x-version", "?"), respuesta.status
    except urllib.error.HTTPError as error:
        return error.headers.get("x-version", "?"), error.code
    except (urllib.error.URLError, ConnectionError, TimeoutError):
        return "sin respuesta", 599


def main() -> None:
    url, total = sys.argv[1].rstrip("/"), int(sys.argv[2])
    with ThreadPoolExecutor(max_workers=10) as hilos:
        resultados = list(hilos.map(lambda _: una_peticion(url), range(total)))
    por_version = Counter(version for version, codigo in resultados if codigo != 599)
    sin_respuesta = sum(1 for _, codigo in resultados if codigo == 599)
    errores = sum(1 for _, codigo in resultados if 500 <= codigo < 599)
    print(f"Trafico enviado: {total} peticiones a {url}")
    for version, cantidad in sorted(por_version.items()):
        print(f"  version {version:<10} {cantidad:>5} peticiones  ({cantidad / total:6.1%})")
    print(f"  errores 5xx        {errores:>5}")
    if sin_respuesta:
        print(f"  sin respuesta      {sin_respuesta:>5}  (pod apagandose)")


if __name__ == "__main__":
    main()
