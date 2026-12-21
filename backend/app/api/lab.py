import json
from time import perf_counter
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from app.database.sqlite import connect, now
from app.detection.engine import run
from app.services.reports import csv_export, pdf_export
from app.services.synthetic import SCENARIOS, Generator, generate, imported

router = APIRouter(prefix="/api/v1")


class ImportData(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(max_length=1048576)


class Experiment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    yaml: str = Field(max_length=32768)
    dataset: str = Field(max_length=64)


def store(request):
    return connect(request.app.state.database)


def value_or_error(fn, *args):
    try:
        return fn(*args)
    except ValueError as error:
        raise HTTPException(422, str(error)[:250]) from None


def save_dataset(request, data):
    events = data.pop("events")
    data.update(id=str(uuid4()), created=now(), quantity=len(events))
    with store(request) as db:
        db.execute(
            "INSERT INTO datasets VALUES(?,?,?)",
            (data["id"], json.dumps(data), json.dumps(events)),
        )
    return {**data, "events": events}


@router.get("/scenarios")
def scenarios():
    return SCENARIOS


@router.post("/datasets", status_code=201)
def create(body: Generator, request: Request):
    return save_dataset(request, value_or_error(generate, body))


@router.post("/datasets/import", status_code=201)
def upload(body: ImportData, request: Request):
    return save_dataset(request, value_or_error(imported, body.text))


@router.get("/datasets")
def datasets(request: Request):
    with store(request) as db:
        return [
            json.loads(r[0])
            for r in db.execute("SELECT summary FROM datasets ORDER BY rowid DESC")
        ]


@router.get("/datasets/{uid}")
def dataset(uid: str, request: Request):
    with store(request) as db:
        row = db.execute("SELECT * FROM datasets WHERE id=?", (uid,)).fetchone()
    if not row:
        raise HTTPException(404, "Dataset not found.")
    return {**json.loads(row["summary"]), "events": json.loads(row["events"])}


@router.delete("/datasets/{uid}", status_code=204)
def remove_dataset(uid: str, request: Request):
    with store(request) as db:
        if not db.execute("DELETE FROM datasets WHERE id=?", (uid,)).rowcount:
            raise HTTPException(404, "Dataset not found.")


def execute(text, data, request):
    start = perf_counter()
    try:
        result = run(text, data)
    except ValueError as error:
        message = str(error)[:250]
        result = dict(
            status="rejected",
            rule=dict(title="Rejected YAML", id="", level="", tags=[]),
            evaluated=0,
            matched=0,
            scope="none",
            warnings=[message],
            yaml=text,
            duration=round((perf_counter() - start) * 1000, 2),
            metrics=None,
            ids=[],
            fields=[],
            correlations=[],
            explanation=[],
        )
    result.update(
        id=str(uuid4()), created=now(), datasetId=data["id"], datasetTitle=data["title"]
    )
    summary = {
        k: v
        for k, v in result.items()
        if k not in ("yaml", "ids", "correlations", "fields", "explanation")
    }
    with store(request) as db:
        db.execute(
            "INSERT INTO runs VALUES(?,?,?,?)",
            (result["id"], json.dumps(summary), json.dumps(result), json.dumps(data)),
        )
    if result["status"] == "rejected":
        raise HTTPException(422, result["warnings"][0])
    return {**result, "dataset": data}


@router.post("/runs", status_code=201)
def test_rule(body: Experiment, request: Request):
    return execute(body.yaml, dataset(body.dataset, request), request)


@router.get("/runs")
def history(request: Request):
    with store(request) as db:
        return [
            json.loads(r[0])
            for r in db.execute("SELECT summary FROM runs ORDER BY rowid DESC")
        ]


@router.get("/runs/{uid}")
def detail(uid: str, request: Request):
    with store(request) as db:
        row = db.execute(
            "SELECT result,dataset FROM runs WHERE id=?", (uid,)
        ).fetchone()
    if not row:
        raise HTTPException(404, "Test not found.")
    return {**json.loads(row[0]), "dataset": json.loads(row[1])}


@router.post("/runs/{uid}/rerun", status_code=201)
def rerun(uid: str, request: Request):
    snapshot = detail(uid, request)
    return execute(snapshot["yaml"], snapshot["dataset"], request)


@router.delete("/runs/{uid}", status_code=204)
def remove(uid: str, request: Request):
    with store(request) as db:
        if not db.execute("DELETE FROM runs WHERE id=?", (uid,)).rowcount:
            raise HTTPException(404, "Test not found.")


@router.delete("/runs", status_code=204)
def clear(request: Request, confirm: bool = False):
    if not confirm:
        raise HTTPException(400, "Confirm history deletion.")
    with store(request) as db:
        db.execute("DELETE FROM runs")


@router.get("/runs/{uid}/export/{extension}")
def export(uid: str, extension: str, request: Request):
    result = detail(uid, request)
    if result["status"] != "completed":
        raise HTTPException(422, "Only completed tests can be exported.")
    if extension == "csv":
        payload, media = csv_export(result), "text/csv"
    elif extension == "json":
        payload, media = json.dumps(result), "application/json"
    elif extension == "pdf":
        payload, media = pdf_export(result), "application/pdf"
    else:
        raise HTTPException(404, "Choose csv, json or pdf.")
    return Response(
        payload,
        media_type=media,
        headers={
            "Content-Disposition": f'attachment; filename="sigmaforge-{result["id"]}.{extension}"'
        },
    )
