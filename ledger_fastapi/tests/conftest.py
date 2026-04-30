import pytest
from fastapi.testclient import TestClient

from ledger_fastapi.main import _store, app


@pytest.fixture(autouse=True)
def reset_store():
    _store.reset()
    yield
    _store.reset()


@pytest.fixture
def client():
    return TestClient(app)
