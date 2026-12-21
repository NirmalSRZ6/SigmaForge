"""Hand-labeled fixtures independent of the generator and evaluator."""

import json
import sqlite3
from datetime import datetime
from ipaddress import ip_address, ip_network
from pathlib import Path
from uuid import UUID

import pytest
import yaml
from app.database.sqlite import connect, connected, initialize
from app.detection.engine import metrics, run
from app.main import create_app
from app.services.catalog import template
from app.services.reports import safe_cell
from app.services.synthetic import SCENARIOS, Generator, generate, imported
from app.services.validation import inspect
from fastapi.testclient import TestClient

API = "/api/v1/"
RULE = """title: Training sign-ins
id: 1a0f6384-03ad-4aa5-a9c1-aa12dd058a76
level: medium
logsource:
  product: windows
  service: security
detection:
  failed:
    EventID: 4625
    User|startswith: demo
  reviewed:
    Status|contains: approved
  legacy:
    User: 'student-??'
    Computer|endswith: lab
  condition: (failed or legacy) and not reviewed
"""


def event(uid, stamp, user="Demo-1", code=4625, truth=False, **extra):
    return dict(
        id=uid,
        Timestamp="2026-01-01T" + stamp,
        source="Windows Security",
        User=user,
        EventID=code,
        label=truth,
        SourceIp="192.0.2.7",
        **extra,
    )


def test_independent_predictions():
    rows = [
        event("a", "00:00:00Z", truth=True),
        event("b", "00:00:01Z", Status="APPROVED test"),
        event("c", "00:00:02Z", "STUDENT-42", Computer="demo-LAB"),
        event("d", "00:00:03Z", "student-22", truth=True),
        event("e", "00:00:04Z", code=4624),
    ]
    rows[-1]["source"] = "SSH"
    rows[-1]["EventID"] = 4625
    data = imported(json.dumps(rows))
    result = run(RULE, data)
    assert result["ids"] == ["a", "c"]
    assert result["metrics"] == dict(
        tp=1,
        fp=1,
        tn=2,
        fn=1,
        accuracy=0.6,
        precision=0.5,
        recall=0.5,
        f1=0.5,
        fpr=1 / 3,
        fnr=0.5,
    )
    for row in data["events"]:
        row.pop("label")
    assert run(RULE, data)["ids"] == ["a", "c"]
    assert run(RULE, data)["metrics"] is None


@pytest.mark.parametrize(
    "predicted,counts,rates",
    [
        ([True, False], (1, 0, 1, 0), (1, 1, 1, 1, 0, 0)),
        ([True, True], (1, 1, 0, 0), (0.5, 0.5, 1, 2 / 3, 1, 0)),
        ([False, False], (0, 0, 1, 1), (0.5, None, 0, None, 0, 1)),
        ([False, True], (0, 1, 0, 1), (0, 0, 0, None, 1, 1)),
    ],
)
def test_rates(predicted, counts, rates):
    m = metrics([True, False], predicted)
    assert tuple(m[k] for k in ("tp", "fp", "tn", "fn")) == counts
    assert (
        tuple(m[k] for k in ("accuracy", "precision", "recall", "f1", "fpr", "fnr"))
        == rates
    )
    assert metrics([], []) is None


def test_ordered_boundaries():
    rows = [
        event("last", "01:05:01+01:00", code=4624),
        event("second", "00:01:00Z"),
        event("third", "00:05:00Z"),
        event("first", "00:00:00Z"),
        event("other", "00:02:30Z", "different"),
    ]
    data = dict(events=rows, truth=True)
    rule = yaml.safe_dump_all(template("sequence"))
    result = run(rule, data)
    assert result["ids"] == ["first", "second", "third", "last"]
    assert result["scope"] == "scenario" and result["metrics"]["tp"] == 1
    rows[0]["Timestamp"] = rows[2]["Timestamp"]
    assert run(rule, data)["matched"] == 0
    rows[0]["Timestamp"] = "2026-01-01T00:10:01Z"
    assert run(rule, data)["metrics"]["fn"] == 1


def test_distinct_expiry():
    data = dict(
        events=[
            event(str(i), f"00:{minute:02}:00Z", user)
            for i, (minute, user) in enumerate(
                [(0, "a"), (1, "b"), (2, "B"), (6, "c"), (7, "d")]
            )
        ],
        truth=True,
    )
    result = run(yaml.safe_dump_all(template("spray")), data)
    assert result["ids"] == ["2", "3", "4"]
    assert result["correlations"] == ["4"]


def test_catalog_and_bounds():
    nets = list(map(ip_network, ["192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24"]))
    for key in SCENARIOS:
        for size in (10, 1000):
            params = Generator(scenario=key, quantity=size)
            d = generate(params)
            assert d == generate(params)
            assert len({e["id"] for e in d["events"]}) == size
            for e in d["events"]:
                assert datetime.fromisoformat(e["Timestamp"]).utcoffset() is not None
                assert e["Computer"].startswith("lab-") and e["User"].startswith(
                    ("demo-", "staff-")
                )
                assert type(e["label"]) is bool
                assert all(
                    any(ip_address(e[field]) in net for net in nets)
                    for field in ("SourceIp", "DestinationIp")
                    if field in e
                )
                if e["source"] == "Windows Security" and "Status" in e:
                    assert e["EventID"] == (4625 if e["Status"] == "failure" else 4624)


def test_import_boundaries(client):
    row = event("1", "00:00:00Z")
    for text in [
        json.dumps([row, row]),
        json.dumps([dict(row, Timestamp="private-example")]),
        json.dumps([dict(row, Timestamp="2026-01-01")]),
        json.dumps([dict(row, extra="a" * 513)]),
        "\n".join([json.dumps(row)] * 1001),
        " " * 1048577,
    ]:
        r = client.post(API + "datasets/import", json={"text": text})
        assert r.status_code == 422 and "private-example" not in r.text
    assert not client.get(API + "datasets").json()


def test_yaml_limits():
    for text in [
        "a: " + "[" * 15 + "1" + "]" * 15,
        "x: [1,2]\nx: 4",
        "x: &item 3\ny: *item",
        "x: !!str 3",
        "x: " + "a" * 32768,
        RULE.replace("EventID", "label"),
        RULE.replace("and not", "xor"),
    ]:
        assert not inspect(text)["valid"]
    r = inspect(RULE.replace("windows", "fictional"))
    assert r["structure"] == "accepted" and not r["local"] and not r["valid"]


def test_response_headers_and_types(client):
    for response in [
        client.post(API + "validate", content="bad"),
        client.post(
            API + "generate", json={}, headers={"Origin": "https://example.org"}
        ),
        client.get(API + "missing"),
    ]:
        assert response.headers["x-frame-options"] == "DENY"
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.json()["error"]["code"] == response.status_code
    assert (
        client.options(
            API + "rules",
            headers={
                "Origin": "http://127.0.0.1:5173",
                "Access-Control-Request-Method": "PUT",
            },
        ).status_code
        == 200
    )


def test_literal_data_and_snapshot(client):
    title = "Analyst's <review> & notes"
    text = RULE.replace("Training sign-ins", title)
    rule = client.post(API + "rules", json={"yaml": text}).json()
    assert rule["title"] == title
    path = API + "rules/" + rule["id"]
    output = client.get(path + "/download")
    assert output.text == text and output.headers["content-type"].startswith(
        "application/yaml"
    )
    dataset = client.post(
        API + "datasets/import",
        json={
            "text": json.dumps([event("test", "00:00:00Z", CommandLine="[inert text]")])
        },
    ).json()
    result = client.post(
        API + "runs", json={"dataset": dataset["id"], "yaml": text}
    ).json()
    assert rule["revision"] == result["rule"]["revision"]
    updated = client.put(path, json={"yaml": RULE}).json()
    assert updated["revision"] != rule["revision"]
    client.delete(path)
    run_path = API + "runs/" + result["id"]
    assert client.get(run_path).json()["yaml"] == text
    for ext, mime in [
        ("csv", "text/csv"),
        ("json", "application/json"),
        ("pdf", "application/pdf"),
    ]:
        report = client.get(run_path + "/export/" + ext)
        assert report.headers["content-type"].startswith(mime)
        assert report.headers["content-disposition"].endswith(
            result["id"] + "." + ext + '"'
        )
    for v in [" ＋x", " @demo", "-3", "\t=2"]:
        assert safe_cell(v).startswith("'")


def test_migration_rollback_restart(tmp_path: Path):
    path = tmp_path / "with spaces" / "db.sqlite3"
    path.parent.mkdir()
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE metadata (key TEXT PRIMARY KEY,value TEXT NOT NULL)")
        db.execute("INSERT INTO metadata VALUES ('local','keep')")
    db.close()
    initialize(path)
    with pytest.raises(sqlite3.IntegrityError), connect(path) as db:
        db.execute("DELETE FROM metadata WHERE key='local'")
        db.execute("INSERT INTO metadata VALUES ('schema','bad')")
    with TestClient(create_app(path), base_url="http://localhost") as c:
        rules = c.get(API + "rules").json()
        assert len({UUID(r["id"]) for r in rules}) == 17
        assert all(inspect(r["yaml"])["local"] for r in rules)
        assert c.post(API + "rules", json={"yaml": RULE}).status_code == 201
    with TestClient(create_app(path), base_url="http://localhost") as c:
        assert len(c.get(API + "rules").json()) == 18
    with connect(path) as db:
        assert (
            db.execute("SELECT value FROM metadata WHERE key='local'").fetchone()[0]
            == "keep"
        )
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        db.execute("ALTER TABLE runs RENAME TO archived")
    assert not connected(path)


def test_offline_catalog_and_execution(monkeypatch):
    import diskcache
    import requests

    def forbidden(*args, **kwargs):
        pytest.fail("Local validation should not initialize a cache or HTTP client request.")

    monkeypatch.setattr(diskcache.Cache, "__init__", forbidden)
    monkeypatch.setattr(requests.Session, "request", forbidden)
    data=generate(Generator(scenario="powershell",quantity=10))
    for key in ["powershell", "sequence", "spray"]:
        assert run(yaml.safe_dump_all(template(key)),data)["status"]=="completed"
