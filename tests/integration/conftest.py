import pytest
from fastapi.testclient import TestClient

from app import main
from app.db import Repositorio


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    """La API completa con una base SQLite real en un archivo temporal."""
    repo = Repositorio(str(tmp_path / "tienda.db"))
    monkeypatch.setattr(main, "repositorio", repo)
    with TestClient(main.app) as cliente:
        yield cliente
