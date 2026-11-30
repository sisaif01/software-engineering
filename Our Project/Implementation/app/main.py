"""Smart Campus Management System – application entry point.

Run with:  uvicorn app.main:app --reload
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from .api import attendance, bookings, campus, courses, users
from .config import settings
from .database import create_tables
from .errors import ServiceError

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    create_tables()  # creates any missing tables; database/schema.sql is the reference schema
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Smart Campus Management System",
        version="1.0.0",
        description="Team F, Dongshin University – REST API for the Smart Campus Management System.",
        lifespan=lifespan,
    )

    # Signed session cookie; it expires after the configured idle period (NFR-SEC-04).
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.secret_key,
        session_cookie="smart_campus_session",
        max_age=settings.session_max_age_seconds,
        same_site="lax",
        https_only=settings.https_only_cookies,
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        return response

    @app.exception_handler(ServiceError)
    async def service_error(_request: Request, exc: ServiceError):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, exc: RequestValidationError):
        problems = []
        for error in exc.errors():
            field = ".".join(str(part) for part in error["loc"] if part not in ("body", "query", "path"))
            message = error["msg"].removeprefix("Value error, ")
            problems.append(f"{field}: {message}" if field else message)
        return JSONResponse(status_code=422, content={"detail": "; ".join(problems)})

    for module in (users, courses, attendance, bookings, campus):
        app.include_router(module.router, prefix="/api")

    @app.get("/api/health", tags=["System"])
    def health():
        return {"status": "ok"}

    if FRONTEND_DIR.exists():
        app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
    return app


app = create_app()
