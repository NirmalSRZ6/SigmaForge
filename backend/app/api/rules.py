import re
from uuid import uuid4

import yaml
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from app.database.sqlite import connect, get_rule, save_rule, unpack
from app.services.catalog import (
    COUNTS,
    EXAMPLES,
    SOURCES,
    TECHNIQUES,
    idea_key,
    template,
)
from app.services.validation import inspect, read

router = APIRouter(prefix="/api/v1")


class Content(BaseModel):
    model_config = ConfigDict(extra="forbid")
    yaml: str = Field(max_length=32768)


class Draft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    idea: str = Field(default="", max_length=256)
    key: str = Field(default="failure", max_length=64)
    source: str = Field(default="", max_length=64)
    selection: str = Field(default="", max_length=4096)
    metadata: dict[str, str | list[str]] = {}


@router.get("/templates")
def templates():
    return dict(
        templates={**{k: v[0] for k, v in EXAMPLES.items()}, **COUNTS},
        sources=list(SOURCES),
        techniques=TECHNIQUES,
    )


@router.post("/generate")
def generate(body: Draft):
    try:
        if len(str(body.metadata)) > 16384:
            raise ValueError("Reduce rule metadata to 16 KiB.")
        key = idea_key(body.idea) if body.idea else body.key
        remaining = re.sub(
            r"\b\d+\s+(?:failed|failures|accounts)\b|\b\d+\s*(?:minutes?|mins?|m|seconds?|s|hours?|h)\b",
            "",
            body.idea.lower(),
        )
        if re.search(r"\d", remaining) or (
            key not in COUNTS and re.search(r"\d", body.idea)
        ):
            raise ValueError(
                "Only count templates accept numeric thresholds and windows."
            )
        docs = template(key, body.idea)
        root = docs[-1]
        if body.source or body.selection:
            if len(docs) > 1:
                raise ValueError("Edit linked sources and selections in YAML.")
            if body.source:
                if body.source not in SOURCES:
                    raise ValueError("Choose a known source.")
                root["logsource"] = SOURCES[body.source]
            if body.selection:
                parts = read(body.selection)
                if len(parts) != 1:
                    raise ValueError("Supply one detection mapping.")
                root["detection"] = parts[0]
        if set(body.metadata) - set(
            [
                "title",
                "description",
                "author",
                "id",
                "date",
                "status",
                "level",
                "references",
                "falsepositives",
                "tags",
            ]
        ):
            raise ValueError("Unsupported metadata.")
        root.update(body.metadata)
        text = yaml.safe_dump_all(docs, sort_keys=False, allow_unicode=True)
        return dict(yaml=text, key=key, **inspect(text))
    except (ValueError, OverflowError) as error:
        raise HTTPException(422, str(error)[:250]) from None


@router.post("/validate")
def validate(body: Content):
    return inspect(body.yaml)


@router.get("/rules")
def listing(request: Request):
    with connect(request.app.state.database) as db:
        return [
            unpack(row)
            for row in db.execute("SELECT * FROM rules ORDER BY modified DESC")
        ]


@router.post("/rules", status_code=201)
def create(body: Content, request: Request):
    with connect(request.app.state.database) as db:
        return save_rule(db, body.yaml)


@router.get("/rules/{uid}")
def detail(uid: str, request: Request):
    with connect(request.app.state.database) as db:
        return get_rule(db, uid)


@router.put("/rules/{uid}")
def update(uid: str, body: Content, request: Request):
    with connect(request.app.state.database) as db:
        return save_rule(db, body.yaml, uid)


@router.delete("/rules/{uid}", status_code=204)
def delete(uid: str, request: Request):
    with connect(request.app.state.database) as db:
        get_rule(db, uid)
        db.execute("DELETE FROM rules WHERE id=?", (uid,))


@router.post("/rules/{uid}/duplicate", status_code=201)
def duplicate(uid: str, request: Request):
    with connect(request.app.state.database) as db:
        docs = read(get_rule(db, uid)["yaml"])
        for doc in docs:
            doc["id"] = str(uuid4())
        docs[-1]["title"] = docs[-1]["title"][:152] + " (copy)"
        return save_rule(db, yaml.safe_dump_all(docs, sort_keys=False))


@router.get("/rules/{uid}/download")
def download(uid: str, request: Request):
    rule = detail(uid, request)
    return Response(
        rule["yaml"],
        media_type="application/yaml",
        headers={"Content-Disposition": f'attachment; filename="{rule["id"]}.yml"'},
    )
