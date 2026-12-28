"""
EduPilot AI – FastAPI Application Entry Point
"""

import asyncio
import logging
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.v1.router import api_router
from app.config import settings
from app.core.logging import setup_logging
from app.database import Base, engine
from app.models import *  # noqa: F401, F403  – ensure all models are registered

logger = logging.getLogger(__name__)

# The deployed GitHub Pages frontend is always allowed, even if
# ALLOWED_ORIGINS is mis-set on the host.
FRONTEND_ORIGIN = "https://ps-sonam-giri.github.io"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    setup_logging()

    # Ensure upload and reports dirs exist
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.reports_dir).mkdir(parents=True, exist_ok=True)

    # Create tables if missing (fresh free-tier Postgres has no migrations run).
    # Non-fatal: /health must still answer if the DB is briefly unreachable.
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    except Exception as exc:  # noqa: BLE001
        logger.warning("DB table init failed: %s", exc)

    # Seed demo data if empty (free-tier demo; idempotent).
    try:
        import sys

        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from seed_demo import main as seed_main

        await seed_main(dispose_engine=False)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Demo seed failed: %s", exc)

    yield

    # Cleanup
    await engine.dispose()


app = FastAPI(
    title=settings.app_name,
    description="Multi-Agent AI System for Study Abroad Planning",
    version="1.0.0",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    # Don't publish the full API schema in production either.
    openapi_url="/openapi.json" if settings.debug else None,
    lifespan=lifespan,
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Return JSON (with CORS, via middleware) instead of a bare 500 page.

    Previously an unhandled error produced a plain-text 500 *without* CORS
    headers, so the browser reported a misleading CORS failure.
    """
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    # This handler runs outside CORSMiddleware, so echo an allowed Origin
    # ourselves or the browser masks the real error as a CORS failure.
    headers = {}
    origin = request.headers.get("origin", "")
    if origin in set(settings.cors_origins + [FRONTEND_ORIGIN]):
        headers["Access-Control-Allow-Origin"] = origin
        headers["Vary"] = "Origin"
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. Please try again."},
        headers=headers,
    )


# ── Rate limiting (in-memory, per instance) ───────────────────────────────────
# Expensive / abusable endpoints: LLM chat & runs, live web tuition, report
# email (spam-relay risk) and document upload. Generous enough for a demo,
# tight enough to stop a script draining the free Gemini quota.
_RATE_LIMITS = [
    ("/api/v1/agents/chat", 20),
    ("/api/v1/agents/run", 20),
    ("/api/v1/universities/live-tuition", 20),
    ("/api/v1/reports/email", 5),
    ("/api/v1/profile/upload-document", 20),
]
_hits: dict[str, deque] = defaultdict(deque)


async def _rate_limit_and_headers(request: Request, call_next):
    if request.method == "POST":
        for prefix, per_minute in _RATE_LIMITS:
            if request.url.path.startswith(prefix):
                forwarded = request.headers.get("x-forwarded-for", "")
                client = (
                    forwarded.split(",")[0].strip()
                    or (request.client.host if request.client else "unknown")
                )
                key = f"{prefix}:{client}"
                now = time.monotonic()
                bucket = _hits[key]
                while bucket and bucket[0] < now - 60:
                    bucket.popleft()
                if len(bucket) >= per_minute:
                    return JSONResponse(
                        status_code=429,
                        content={
                            "detail": "Too many requests. Please wait a minute and try again."
                        },
                        headers={"Retry-After": "60"},
                    )
                bucket.append(now)
                break

    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault(
        "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
    )
    if settings.app_env == "production":
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )
    return response


# ── Middleware ────────────────────────────────────────────────────────────────
app.add_middleware(BaseHTTPMiddleware, dispatch=_rate_limit_and_headers)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(dict.fromkeys(settings.cors_origins + [FRONTEND_ORIGIN])),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

# ── Routes ────────────────────────────────────────────────────────────────────
app.include_router(api_router)


@app.get("/", tags=["Health"])
async def root():
    return {"service": settings.app_name, "status": "ok", "health": "/health"}


@app.get("/health", tags=["Health"])
async def health_check():
    """Liveness only (Render health check): fast, no DB dependency."""
    return {"status": "ok", "service": settings.app_name, "env": settings.app_env}


@app.get("/health/ready", tags=["Health"])
async def readiness_check():
    """Readiness: verifies the database answers (2s budget)."""
    try:
        async with engine.connect() as conn:
            await asyncio.wait_for(conn.execute(text("SELECT 1")), timeout=2.0)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Readiness DB check failed: %s", exc)
        return JSONResponse(
            status_code=503, content={"status": "degraded", "database": "unreachable"}
        )
    return {"status": "ok", "database": "ok"}
