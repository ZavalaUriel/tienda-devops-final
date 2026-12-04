"""Prueba de rendimiento con Locust.

Criterio de aceptacion (lo revisa el evento quitting): menos de 1 % de errores y p95 < 300 ms.
Uso: locust -f tests/performance/locustfile.py --headless -u 50 -r 10 -t 60s --host URL
"""

import random

from locust import HttpUser, between, events, task

P95_MAXIMO_MS = 300
ERRORES_MAXIMOS = 0.01


class Cliente(HttpUser):
    wait_time = between(0.1, 0.5)

    @task(5)
    def precio(self):
        self.client.get(
            "/precio",
            params={"precio": random.randint(50, 3000), "descuento": random.choice([0, 10, 25])},
            name="/precio",
        )

    @task(3)
    def catalogo(self):
        self.client.get("/productos")

    @task(2)
    def producto(self):
        self.client.get(f"/productos/{random.randint(1, 4)}", name="/productos/{id}")

    @task(1)
    def inicio(self):
        self.client.get("/")


@events.quitting.add_listener
def revisar_criterios(environment, **_):
    stats = environment.stats.total
    if stats.num_requests == 0:
        return
    p95 = stats.get_response_time_percentile(0.95)
    print(f"Peticiones: {stats.num_requests}  Errores: {stats.fail_ratio:.2%}  p95: {p95} ms")
    if stats.fail_ratio > ERRORES_MAXIMOS or p95 > P95_MAXIMO_MS:
        print("Rendimiento FUERA del criterio")
        environment.process_exit_code = 1
    else:
        print("Rendimiento dentro del criterio")
        environment.process_exit_code = 0
