import json

import pytest
import yaml
from app.detection.engine import matches, metrics, run
from app.services.catalog import template
from app.services.synthetic import SCENARIOS, Generator, generate, imported


def sample(key, n=10, pct=30):
    return generate(Generator(scenario=key, quantity=n, suspicious=pct))


def detect(key, data):
    return run(yaml.safe_dump_all(template(key)), data)


@pytest.mark.parametrize("key", SCENARIOS)
def test_scenarios(key):
    data = sample(key, 50)
    assert data == sample(key, 50)
    assert len(data["events"]) == 50
    assert imported(json.dumps(data["events"]))["events"] == data["events"]
    if data["target"] != "custom":
        result = detect(data["target"], data)
        assert result["matched"] > 0
        if key == "normal":
            assert result["metrics"]["tp"] == 0
        else:
            assert result["metrics"]["tp"] > 0


def test_scores():
    m = metrics([True, True, False, False, False], [True, False, True, True, False])
    assert (m["tp"], m["fn"], m["fp"], m["tn"]) == (1, 1, 2, 1)
    assert (
        m["precision"] == 1 / 3 and m["recall"] == 0.5 and m["f1"] == pytest.approx(0.4)
    )
    assert m["accuracy"] == 0.4 and m["fpr"] == 2 / 3 and m["fnr"] == 0.5
    assert metrics([False], [False])["precision"] is None
    assert metrics([None], [True]) is None


def test_window():
    data = sample("brute")
    doc = template("brute")
    for span, count in [("20s", 3), ("19s", 0)]:
        doc[-1]["correlation"]["timespan"] = span
        result = run(yaml.safe_dump_all(doc), data)
        assert result["scope"] == "scenario" and result["matched"] == count
    assert detect("spray", data)["matched"] == 0
    assert detect("sequence", sample("sequence", 10, 40))["matched"] == 4
    assert detect("sequence", sample("sequence"))["matched"] == 0


def test_conditions():
    d = template("powershell")[0]
    d["detection"] = {
        "shell": {"Image|endswith": "EXE"},
        "office": {"ParentImage|contains": "word"},
        "skip": {"Absent|exists": True},
        "condition": "(shell and office) or (skip and not office)",
    }
    data = sample("powershell")
    result = run(yaml.safe_dump(d), data)
    assert result["matched"] == 4
    assert result["metrics"]["fp"] == 1 and result["metrics"]["tn"] == 6
    assert result["metrics"]["precision"] == 0.75
    assert detect("powershell", sample("normal"))["matched"] == 0
    d["detection"]["shell"] = {"Image|unsupported": "test"}
    with pytest.raises(ValueError):
        run(yaml.safe_dump(d), data)


@pytest.mark.parametrize(
    "spec,val,hit",
    [
        ("A", "a?*", True),
        ("A|contains", "BC", True),
        ("A|startswith", "ab", True),
        ("A|endswith", "c", True),
        ("B|exists", False, True),
        ("B", "", False),
        ("A", ["ABC", "x"], True),
        ("A", "bc", False),
    ],
)
def test_ops(spec, val, hit):
    assert matches({"A": "abc"}, spec, val) == hit


@pytest.mark.parametrize(
    "bad", ["{}", "[]", "{", "[1]", '{"source":"SSH","x":[]}', "[[]]", '{"a":1,"a":2}']
)
def test_bad_data(bad):
    with pytest.raises(ValueError):
        imported(bad)


def test_snapshots(client):
    base = "/api/v1/"
    data = client.post(
        base + "datasets", json={"scenario": "brute", "quantity": 1000}
    ).json()
    assert len(data["events"]) == 1000
    assert (
        client.post(
            base + "datasets", json={"scenario": "brute", "quantity": 5000}
        ).status_code
        == 422
    )
    event = data["events"][0]
    event.pop("label")
    body = {"text": json.dumps(event)}
    saved = client.post(base + "datasets/import", json=body).json()
    request = {"dataset": saved["id"], "yaml": yaml.safe_dump_all(template("failure"))}
    result = client.post(base + "runs", json=request).json()
    assert result["metrics"] is None
    assert client.delete(base + "datasets/" + saved["id"]).status_code == 204
    url = base + "runs/" + result["id"]
    assert client.get(url).json()["dataset"]["events"] == [event]
    assert client.post(url + "/rerun").json()["ids"] == result["ids"]
    request.update(dataset=data["id"], yaml="[bad")
    assert client.post(base + "runs", json=request).status_code == 422
    assert client.get(base + "runs").json()[0]["status"] == "rejected"
    assert client.delete(url).status_code == 204
    assert client.delete(base + "runs").status_code == 400
    assert client.delete(base + "runs?confirm=true").status_code == 204


def test_missing_labels_and_zero_f1():
    assert metrics([True, False], [False, True])["f1"] is None
    assert metrics([True], [False])["f1"] is None
    row = sample("normal")["events"][0]
    row["label"] = "false"
    with pytest.raises(ValueError):
        imported(json.dumps(row))
