import pytest
from app.database.sqlite import initialize
from app.services.catalog import COUNTS, EXAMPLES
from app.services.validation import inspect

BASE = "/api/v1"


def test_catalog(client):
    rules = client.get(BASE + "/rules").json()
    assert len(rules) == 17
    for rule in rules:
        assert inspect(rule["yaml"])["valid"]
    for key in [*EXAMPLES, *COUNTS]:
        assert client.post(BASE + "/generate", json={"key": key}).json()["valid"]


def test_workflow(client):
    idea = {"idea": "Detect 4 failed logins within 6 minutes"}
    data = client.post(BASE + "/generate", json=idea).json()
    assert "gte: 4" in data["yaml"] and "timespan: 6m" in data["yaml"]
    resource = BASE + "/rules"
    body = {"yaml": data["yaml"]}
    result = client.post(resource, json=body)
    assert result.status_code == 201
    path = resource + "/" + result.json()["id"]
    assert client.post(resource, json=body).status_code == 409
    body["yaml"] = data["yaml"].replace("Repeated", "Recurring")
    assert client.put(path, json=body).status_code == 200
    initialize(client.app.state.database)
    assert client.get(path + "/download").text == body["yaml"]
    assert client.post(path + "/duplicate").status_code == 201
    assert client.delete(path).status_code == 204
    assert client.get(path).status_code == 404
    assert (
        client.post(BASE + "/generate", json={"idea": "Detect everything"}).status_code
        == 422
    )


@pytest.mark.parametrize(
    "bad",
    ["[", "a: 3\na: 4", "a: &a [*a]", "!!python/object:foo {}", "a: 3", "[" * 1000],
)
def test_reject_yaml(client, bad):
    assert not client.post(BASE + "/validate", json={"yaml": bad}).json()["valid"]


@pytest.mark.parametrize(
    "old,new",
    [
        ("condition: selection", "condition: missing"),
        ("EventID", "EventID|re"),
        ("level: low", "level: severe"),
        ("id: ", "id: bad"),
        ("windows", "linux"),
        ("EventID", "EventID|contains"),
    ],
)
def test_invalid_features(client, old, new):
    text = client.post(BASE + "/generate", json={}).json()["yaml"].replace(old, new)
    assert not inspect(text)["valid"]
    assert client.post(BASE + "/rules", json={"yaml": text}).status_code == 422


@pytest.mark.parametrize(
    "idea,expected",
    [
        ("Detect multiple failed login attempts.", "brute"),
        ("Detect suspicious PowerShell execution.", "powershell"),
        ("Detect unauthorized account creation.", "account"),
        ("Detect successful login after repeated failed attempts.", "sequence"),
        ("Detect unexpected administrator privilege changes.", "admin"),
        ("Detect unusual outbound network connections.", "network"),
        ("Detect repeated SSH authentication failures.", "ssh"),
        ("Detect failed logins followed by successful login.", "sequence"),
    ],
)
def test_requested_ideas(client, idea, expected):
    result = client.post(BASE + "/generate", json={"idea": idea}).json()
    assert result["key"] == expected and result["valid"]


def test_qualifiers(client):
    for idea in [
        "powershell during lunch",
        "failed login from mars",
        "network outage",
        "multiple failed logins except guests",
    ]:
        assert client.post(BASE + "/generate", json={"idea": idea}).status_code == 422
