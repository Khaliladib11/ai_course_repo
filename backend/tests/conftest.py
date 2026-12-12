import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from main import app  # noqa: E402


@pytest.fixture(autouse=True)
def temp_database(tmp_path, monkeypatch):
    """Every test gets its own temporary database, never backend/cyberlens.db."""
    path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_PATH", str(path))
    monkeypatch.delenv("COOKIE_SECURE", raising=False)
    return path


@pytest.fixture
def client(temp_database):
    # The context manager runs the app's lifespan, which applies the migrations.
    with TestClient(app) as c:
        yield c


@pytest.fixture
def make_client(temp_database):
    """Extra clients with their own cookie jars, for tests with several players."""
    clients = []

    def make():
        c = TestClient(app)
        c.__enter__()
        clients.append(c)
        return c

    yield make
    for c in clients:
        c.__exit__(None, None, None)
