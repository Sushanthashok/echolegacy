"""
EchoLegacy – FastAPI application entry point.
"""
import logging
import os
import sys
import time
import uuid

# Ensure backend directory is in sys.path
_backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import SessionLocal, check_database_connection, create_fts_tables, create_tables

# Import all models to register them with SQLAlchemy before create_all
import app.models  # noqa: F401

from app.api import auth, community, families, media, moderation, sessions, stories, admin
from app.services import family_service, storage_service

settings = get_settings()
logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: validate secrets, create DB tables, FTS5 tables, storage directories."""
    logger.info("Starting EchoLegacy API (env=%s)", settings.app_env)
    settings.validate_production_secrets()
    create_tables()
    create_fts_tables(settings.database_url)
    os.makedirs(settings.audio_storage_path, exist_ok=True)
    os.makedirs(settings.media_storage_path, exist_ok=True)
    try:
        db = SessionLocal()
        family_service.ensure_demo_family_migration(db)
        db.close()
    except Exception as exc:
        logger.warning("Demo family migration skipped: %s", exc)
    logger.info("Database and storage initialized")
    yield
    logger.info("Shutting down EchoLegacy API")


app = FastAPI(
    title="EchoLegacy API",
    description="AI-Powered Oral History Preservation System",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Family-Id"],
)


# GZip Compression for JSON responses
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Security Headers & Request-ID Middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    req_id = request.headers.get("x-request-id") or str(uuid.uuid4())[:8]
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
    response.headers["X-Request-Id"] = req_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; "
        "img-src 'self' data: blob: https:; "
        "media-src 'self' blob: https:; "
        "connect-src 'self' https:; "
        "object-src 'none'; "
        "frame-ancestors 'none'; "
        "base-uri 'self'"
    )
    if settings.app_env == "production":
        logger.info("req_id=%s method=%s path=%s status=%s ms=%.1f", req_id, request.method, request.url.path, response.status_code, elapsed_ms)
    return response


# Routers
app.include_router(auth.router)
app.include_router(families.router)
app.include_router(community.router)
app.include_router(media.router)
app.include_router(moderation.router)
app.include_router(sessions.router)
app.include_router(stories.router)
app.include_router(admin.router)

# Audio storage directory
os.makedirs(settings.audio_storage_path, exist_ok=True)


@app.get("/health")
def health():
    return {"status": "ok", "version": "1.0.0"}


@app.get("/health/ready")
def health_ready():
    # Verify storage and database readiness
    storage_ok, storage_status = storage_service.check_storage_ready()
    db_ok = check_database_connection()
    ready = storage_ok and db_ok
    payload = {
        "status": "ready" if ready else "unhealthy",
        "storage": storage_status,
        "database": "ok" if db_ok else "error",
    }
    return JSONResponse(status_code=200 if ready else 503, content=payload)
