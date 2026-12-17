"""The API. It keeps nothing in memory between requests, so several copies can run side by side."""

import logging
import re
import socket
import time
import uuid
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import accounts, progress
from app.config import get_settings
from app.db import get_engine
from app.logging_setup import configure_logging

log = logging.getLogger("course")
REQUEST_ID = re.compile(r"[A-Za-z0-9-]{8,64}")


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    hidden = settings.is_production
    app = FastAPI(
        title="Sensor to service: progress API",
        docs_url=None if hidden else "/api/docs",
        redoc_url=None,
        openapi_url=None if hidden else "/api/openapi.json",
    )

    def error(request: Request, status: int, detail: str, **extra: object) -> JSONResponse:
        rid = getattr(request.state, "request_id", None)
        return JSONResponse({"detail": detail, "request_id": rid, **extra}, status_code=status)

    @app.middleware("http")
    async def guard(request: Request, call_next):
        given, started = request.headers.get("x-request-id", ""), time.perf_counter()
        request.state.request_id = given if REQUEST_ID.fullmatch(given) else uuid.uuid4().hex
        response = None
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            origin, length = request.headers.get("origin"), request.headers.get("content-length")
            if origin and urlsplit(origin).netloc != request.headers.get("host"):
                response = error(request, 403, "This request came from another site.")
            elif length is None and "transfer-encoding" in request.headers:
                response = error(request, 411, "Send a Content-Length header.")
            elif length and (not length.isdigit() or int(length) > settings.max_body_bytes):
                response = error(request, 413, "The request is too large.")
        response = response or await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["X-Served-By"] = socket.gethostname()  # shows which copy answered
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        level = logging.DEBUG if request.url.path.startswith("/api/health") else logging.INFO
        log.log(  # no body, email, cookie or query string in the log
            level,
            "request",
            extra={
                "request_id": request.state.request_id,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": round((time.perf_counter() - started) * 1000, 1),
            },
        )
        return response

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.host_list)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        response = error(request, exc.status_code, str(exc.detail))
        response.headers.update(exc.headers or {})
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Names and messages only: the input could be a password.
        fields = [
            {"field": ".".join(str(p) for p in e["loc"][1:]), "message": e["msg"]}
            for e in exc.errors()
        ]
        return error(request, 422, "Some fields are not valid.", fields=fields[:20])

    @app.exception_handler(OperationalError)
    async def database_down(request: Request, exc: DBAPIError) -> JSONResponse:
        log.error("database unavailable: %s", type(exc.orig).__name__)
        return error(request, 503, "The database is not reachable. Try again shortly.")

    @app.get("/api/health/live")
    def live() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/health/ready")
    def ready() -> dict[str, str]:
        try:
            with get_engine().connect() as connection:
                connection.execute(text("SELECT 1 FROM users LIMIT 1"))
        except DBAPIError:
            raise HTTPException(503, "The database is not ready.") from None
        return {"status": "ok"}

    @app.get("/api/config")
    def config(request: Request) -> dict[str, bool]:
        return {
            "accounts": True,
            "registration": settings.allow_registration,
            "has_session": accounts.COOKIE in request.cookies,
        }

    app.include_router(accounts.router)
    app.include_router(progress.router)
    return app
