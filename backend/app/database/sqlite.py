import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

import yaml
from fastapi import HTTPException

from app.services.catalog import COUNTS, EXAMPLES, template
from app.services.validation import inspect


def initialize(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=2)) as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        db.execute("INSERT OR IGNORE INTO metadata VALUES (?, ?)", ("schema", "1"))

        db.row_factory = sqlite3.Row
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version > 4:
            raise RuntimeError("Database was created by a newer SigmaForge version.")
        if version < 2:
            db.execute("""CREATE TABLE rules (
                id TEXT PRIMARY KEY NOT NULL, title TEXT NOT NULL, yaml TEXT NOT NULL,
                category TEXT NOT NULL, level TEXT NOT NULL CHECK(level IN ('informational','low','medium','high','critical')),
                valid INTEGER NOT NULL CHECK(valid IN (0,1)), created TEXT NOT NULL,
                modified TEXT NOT NULL, tags TEXT NOT NULL, bundled INTEGER NOT NULL DEFAULT 0)""")
            for key in [*EXAMPLES, *COUNTS]:
                save_rule(
                    db,
                    yaml.safe_dump_all(template(key, seed=True), sort_keys=False),
                    bundled=True,
                )
            db.execute("PRAGMA user_version=2")
        if version < 3:
            db.execute("""CREATE TABLE datasets(
                id TEXT PRIMARY KEY NOT NULL, summary TEXT NOT NULL, events TEXT NOT NULL)""")
            db.execute("""CREATE TABLE runs(
                id TEXT PRIMARY KEY NOT NULL, summary TEXT NOT NULL,
                result TEXT NOT NULL, dataset TEXT NOT NULL)""")
            db.execute("PRAGMA user_version=3")
        if version < 4:
            db.execute(
                "CREATE INDEX IF NOT EXISTS rules_modified ON rules(modified DESC)"
            )
            db.execute("PRAGMA user_version=4")


@contextmanager
def connect(path):
    with (
        closing(sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=5)) as db,
        db,
    ):
        db.row_factory = sqlite3.Row
        yield db


def now():
    return datetime.now(UTC).isoformat()


def save_rule(db, text, replace=None, bundled=False):
    check = inspect(text)
    if not check["valid"]:
        raise HTTPException(422, check["errors"][0])
    data = check["metadata"]
    data.update(
        yaml=text, tags=json.dumps(data["tags"]), modified=now(), bundled=int(bundled)
    )
    if replace:
        if replace != data["id"]:
            raise HTTPException(409, "Keep the saved UUID or create a new rule.")
        cursor = db.execute(
            """UPDATE rules SET title=:title,yaml=:yaml,category=:category,
            level=:level,valid=1,modified=:modified,tags=:tags,bundled=0 WHERE id=:id""",
            data,
        )
        if not cursor.rowcount:
            raise HTTPException(404, "Rule not found.")
    else:
        try:
            db.execute(
                "INSERT INTO rules VALUES (:id,:title,:yaml,:category,:level,1,:created,:modified,:tags,:bundled)",
                data,
            )
        except sqlite3.IntegrityError:
            raise HTTPException(
                409, "UUID already saved. Duplicate for a new ID."
            ) from None
    return get_rule(db, data["id"])


def unpack(row):
    return {
        **row,
        "tags": json.loads(row["tags"]),
        "revision": sha256(row["yaml"].encode()).hexdigest(),
    }


def get_rule(db, uid):
    row = db.execute("SELECT * FROM rules WHERE id=?", (uid,)).fetchone()
    if not row:
        raise HTTPException(404, "Rule not found.")
    return unpack(row)


def connected(path: Path) -> bool:
    try:
        with closing(
            sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=2)
        ) as db:
            for query in (
                "SELECT id,yaml FROM rules LIMIT 0",
                "SELECT id,events FROM datasets LIMIT 0",
                "SELECT id,result FROM runs LIMIT 0",
            ):
                db.execute(query)
            return db.execute(
                "SELECT value FROM metadata WHERE key = ?", ("schema",)
            ).fetchone() == ("1",)
    except sqlite3.Error:
        return False
