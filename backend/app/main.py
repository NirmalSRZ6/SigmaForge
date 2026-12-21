import json
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api.health import router
from app.api.lab import router as lab
from app.api.rules import router as rules
from app.database.sqlite import initialize

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
logger = logging.getLogger("sigmaforge")
logger.setLevel(logging.INFO)
logger.addHandler(logging.StreamHandler())
logger.propagate = False


def log(event, **fields):
    logger.info(json.dumps({"event": event, **fields}))


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize(app.state.database)
    log("startup", version=app.version)
    yield
    log("shutdown")


def create_app(database: Path | None = None, *, demo_host: str | None = None) -> FastAPI:
    app = FastAPI(
        title="SigmaForge", version="1.0.0", lifespan=lifespan, redoc_url=None,
        openapi_url=None if demo_host else "/openapi.json"
    )
    app.state.database = (
        database or ROOT / os.getenv("SIGMAFORGE_DB", "data/sigmaforge.sqlite3")
    ).resolve()
    app.include_router(router)
    app.include_router(rules)
    app.include_router(lab)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        return JSONResponse(
            {
                "error": {
                    "code": 422,
                    "message": "Invalid request. Check field types, size and allowed values.",
                }
            },
            422,
        )

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        return JSONResponse(
            {"error": {"code": exc.status_code, "message": exc.detail}},
            status_code=exc.status_code,
            headers=exc.headers,
        )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[] if demo_host else ["http://127.0.0.1:5173", "http://localhost:5173"],
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Content-Type"],
    )
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=[demo_host] if demo_host else ["127.0.0.1", "localhost"])

    async def dispatch(request: Request, call_next):
        def reject(status, message):
            return JSONResponse({"error": {"code": status, "message": message}}, status)

        if not demo_host:
            request.state.database = app.state.database
        if request.method in ("POST", "PUT", "DELETE"):
            origin = request.headers.get("origin")
            if demo_host and origin != f"https://{demo_host}":
                return reject(403, "Origin denied.")
            if not demo_host and origin is not None and origin not in (
                "http://localhost:5173",
                "http://127.0.0.1:5173",
                "http://127.0.0.1:8000",
                "http://localhost:8000",
            ):
                return reject(403, "Origin denied.")
            if request.method in ("POST", "PUT"):
                size = request.headers.get("content-length", "")
                if not size.isdigit() or len(size) > 8 or int(size) > 2_200_000:
                    return reject(413, "Body too large or missing length.")
                if (
                    int(size)
                    and request.headers.get("content-type", "").split(";")[0]
                    != "application/json"
                ):
                    return reject(415, "JSON required.")
        return await call_next(request)

    @app.middleware("http")
    async def protect(request: Request, call_next):
        try:
            response = await dispatch(request, call_next)
        except Exception as exc:  # noqa: BLE001 - API exception boundary
            log("internal_error", kind=type(exc).__name__)
            response = JSONResponse(
                {"error": {"code": 500, "message": "Internal server error"}}, 500
            )
        response.headers.update(
            {
                "X-Content-Type-Options": "nosniff",
                "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
                "X-Frame-Options": "DENY",
                "Referrer-Policy": "no-referrer",
                "Cache-Control": "no-store",
                "Content-Security-Policy": "frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
            }
        )
        log("request", method=request.method, status=response.status_code)
        return response

    return app


app = create_app()
