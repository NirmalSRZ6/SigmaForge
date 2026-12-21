import pytest
from app.main import create_app
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path):
    app = create_app(tmp_path / "storage" / "test.db")
    with TestClient(app, base_url="http://localhost") as session:
        yield session
