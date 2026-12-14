import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import tasks

API_KEY = "test-key-not-a-secret"


@pytest.fixture(autouse=True)
def clean_storage():
    tasks.reset_storage()
    yield
    tasks.reset_storage()


@pytest.fixture(autouse=True)
def api_key_env(monkeypatch):
    """Every test runs with a known, fake API key configured."""
    monkeypatch.setenv("TASKBOARD_API_KEY", API_KEY)


@pytest.fixture
def client():
    """A client that sends the right key on every request."""
    with TestClient(app) as test_client:
        test_client.headers.update({"X-API-Key": API_KEY})
        yield test_client


@pytest.fixture
def anonymous_client():
    """A client that sends no key at all."""
    with TestClient(app) as test_client:
        yield test_client
