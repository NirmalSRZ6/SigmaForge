import csv
from io import StringIO

import yaml
from app.services.catalog import template
from app.services.reports import safe_cell


def test_exports(client):
    base = "/api/v1/"
    data = client.post(
        base + "datasets", json={"scenario": "powershell", "quantity": 10}
    ).json()
    docs = template("powershell")
    docs[0]["title"] = " =SUM(1)"
    r = client.post(
        base + "runs", json={"dataset": data["id"], "yaml": yaml.safe_dump_all(docs)}
    ).json()
    url = base + "runs/" + r["id"] + "/export/"
    assert client.get(url + "json").json() == r
    assert client.get(url + "pdf").content.startswith(b"%PDF")
    rows = list(csv.reader(StringIO(client.get(url + "csv").text)))
    assert len(rows) == 11 and rows[1][1].startswith("'")
    assert sum(row[7] == "True" for row in rows) == 4
    assert client.get(url + "exe").status_code == 404
    for value in ["+cmd", "-1", "\t=1", " @demo"]:
        assert safe_cell(value).startswith("'")


def test_security(client):
    path = "/api/v1/rules"
    assert (
        client.post(
            path, headers={"Origin": "https://example.org"}, json={}
        ).status_code
        == 403
    )
    assert client.post(path, content="not json").status_code == 415
    assert client.post(path, json={"yaml": "a" * 2200000}).status_code == 413
