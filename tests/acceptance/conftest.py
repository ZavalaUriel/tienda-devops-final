import os

import httpx
import pytest

BASE_URL = os.getenv("BASE_URL")


@pytest.fixture(scope="session")
def api():
    """Cliente HTTP contra la imagen Docker ya corriendo (BASE_URL)."""
    if not BASE_URL:
        pytest.skip("BASE_URL no definida: las pruebas de sistema necesitan el contenedor")
    with httpx.Client(base_url=BASE_URL, timeout=5) as cliente:
        yield cliente
