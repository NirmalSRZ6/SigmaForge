"""Single-process, temporary workspaces for the hosted demo only."""

import os
import secrets
import shutil
import tempfile
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

from fastapi import Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.main import create_app

COOKIE = "__Host-sigmaforge"
TTL = 1800
CAPACITY = 48


@dataclass
class Workspace:
    path: Path
    seen: float
    writes: deque = field(default_factory=deque)
    active: int = 0


def allowed(window, limit, now):
    while window and window[0] <= now - 60:
        window.popleft()
    if len(window) >= limit:
        return False
    window.append(now)
    return True


def reject(status, message):
    return JSONResponse({"error": {"code": status, "message": message}}, status)


def build(host, root, assets):
    seed = root / "seed.sqlite3"
    app = create_app(seed, demo_host=host)
    sessions = {}
    opens, requests = deque(), deque()
    app.mount("/assets", StaticFiles(directory=assets / "assets"))

    @app.get("/")
    async def index():
        return FileResponse(assets / "index.html")

    async def route(request, call_next):
        path = request.url.path
        if request.headers.get("host") != host:
            return reject(400, "Unknown host.")
        if path.startswith("/assets/"):
            return await call_next(request)
        now = time.monotonic()
        for key, item in list(sessions.items()):
            if now - item.seen >= TTL and not item.active:
                item.path.unlink(missing_ok=True)
                del sessions[key]
        if path == "/api/v1/health":
            return await call_next(request)
        if not allowed(requests, 1200, now):
            return reject(429, "Demo busy. Try again in a minute.")
        token = request.cookies.get(COOKIE, "")
        space = sessions.get(token)
        if path == "/" and request.method == "GET":
            if not space:
                if len(sessions) >= CAPACITY or not allowed(opens, 30, now):
                    return reject(503, "All demo workspaces are busy. Try again later.")
                token = secrets.token_urlsafe(32)
                dest = root / (secrets.token_hex(16) + ".sqlite3")
                shutil.copyfile(seed, dest)
                space = sessions[token] = Workspace(dest, now)
            space.seen = now
            response = await call_next(request)
            response.set_cookie(COOKIE, token, secure=True, httponly=True, samesite="strict")
            return response
        if not path.startswith("/api/v1/"):
            return reject(404, "Not found.")
        if not space:
            return reject(401, "Workspace expired. Refresh to start a new demo.")
        if request.method not in ("GET", "HEAD"):
            if request.headers.get("origin") != "https://" + host:
                return reject(403, "Origin denied.")
            if not allowed(space.writes, 45, now):
                return reject(429, "Too many changes. Try again in a minute.")
            if request.method != "DELETE" and space.path.stat().st_size >= 12 * 1024**2:
                return reject(413, "Workspace full. Export your results and start a fresh session.")
        if space.active >= 10:
            return reject(429, "Too many simultaneous requests.")
        space.active += 1
        space.seen = now
        request.state.database = space.path
        try:
            return await call_next(request)
        finally:
            space.active -= 1

    @app.middleware("http")
    async def workspace(request: Request, call_next):
        response = await route(request, call_next)
        response.headers.update({
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; "
            "object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
            "Referrer-Policy": "no-referrer",
        })
        return response

    return app


def production():
    host = os.environ["RENDER_EXTERNAL_HOSTNAME"]
    tmp = tempfile.TemporaryDirectory(prefix="sigmaforge-")
    app = build(host, Path(tmp.name), Path("/srv/public"))
    app.state.temporary = tmp
    return app
