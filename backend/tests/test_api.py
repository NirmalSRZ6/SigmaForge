import sqlite3
from contextlib import closing

import pytest

URL = "/api/v1/health"


def test_startup_and_database(client):
    path = client.app.state.database
    assert path.is_file()
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT key, value FROM metadata").fetchall() == [
            ("schema", "1")
        ]


def test_health_contract(client):
    response = client.get(URL)
    assert response.status_code == 200
    assert response.json() == dict(
        status="healthy", backend="connected", database="connected", version="1.0.0"
    )
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"


def test_database_loss(client):
    path = client.app.state.database
    path.unlink()
    result = client.get(URL)
    assert result.status_code == 503
    assert result.json()["database"] == "unavailable"
    assert not path.exists()


def test_missing(client):
    response = client.get("/api/v1/missing")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": 404, "message": "Not Found"}}


@pytest.mark.parametrize("origin", ["http://localhost:5173", "http://127.0.0.1:5173"])
def test_allowed(client, origin):
    response = client.get(URL, headers={"Origin": origin})
    assert response.headers["access-control-allow-origin"] == origin


def test_disallowed(client):
    response = client.options(
        URL,
        headers={
            "Origin": "https://example.org",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_exception(client, monkeypatch):
    def fail(path):
        raise RuntimeError("private detail")

    monkeypatch.setattr("app.api.health.connected", fail)
    response = client.get(URL)
    assert response.status_code == 500
    assert "private detail" not in response.text


def test_docs(client):
    assert client.get("/docs").status_code == 200
    assert URL in client.get("/openapi.json").json()["paths"]
