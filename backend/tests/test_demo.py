from fastapi.testclient import TestClient
from app import demo

HOST = "example.onrender.com"
URL = "https://" + HOST
HEADERS = {"Origin": URL}


def test_demo(tmp_path, monkeypatch):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("demo")
    app = demo.build(HOST, tmp_path, tmp_path)
    with TestClient(app, base_url=URL) as client:
        assert client.get("/api/v1/health").status_code == 200
        assert client.get("/api/v1/rules").status_code == 401
        assert client.get("/docs").status_code == 404
        assert client.get("/", headers={"Host": "other.invalid"}).status_code == 400
        res = client.get("/")
        assert "HttpOnly" in res.headers["set-cookie"]
        a = client.cookies.get(demo.COOKIE)
        assert len(client.get("/api/v1/rules").json()) == 17
        url = "/api/v1/datasets"
        body = {"scenario":"powershell","quantity":10,"seed":42,"suspicious":30}
        assert client.post(url, json=body).status_code == 403
        data = client.post(url, json=body, headers=HEADERS).json()
        item = url + "/" + data["id"]
        client.cookies.clear()
        client.get("/")
        assert client.cookies.get(demo.COOKIE) != a
        assert client.get(url).json() == []
        assert client.get(item).status_code == 404
        assert client.delete(item, headers=HEADERS).status_code == 404
        client.cookies.clear()
        client.cookies.set(demo.COOKIE, a)
        assert client.get(item).status_code == 200
        monkeypatch.setattr(demo, "TTL", 0)
        assert client.get(url).status_code == 401
        assert list(tmp_path.glob("*.sqlite3")) == [tmp_path / "seed.sqlite3"]


def test_budget():
    window = demo.deque()
    assert demo.allowed(window, 1, 0)
    assert not demo.allowed(window, 1, 59)
    assert demo.allowed(window, 1, 60)
