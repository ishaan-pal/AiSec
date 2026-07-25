from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import backend.core.bootstrap_plugins  # noqa: F401 — register loaders, attacks, adapters
from backend.core.logging_config import setup_logging
from backend.core.config import get_settings, get_cors_origins, project_root
from backend.core.auth import FirebaseAuthMiddleware
from backend.core.firebase_auth import firebase_enabled
from backend.db import init_db, migrate_index_json, database_url

setup_logging("INFO")

from backend.api.routes import router
from backend.api.upload_routes import upload_router

_settings = get_settings()

app = FastAPI(
    title=_settings.platform.name,
    description="Adversarial ML evaluation and robustness benchmarking platform.",
    version=_settings.platform.version,
)

app.add_middleware(FirebaseAuthMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.on_event("startup")
def _startup_db() -> None:
    init_db()
    index_path = project_root() / _settings.paths.uploads / "index.json"
    n = migrate_index_json(index_path)
    if n:
        from backend.core.logging_config import get_logger
        get_logger(__name__).info(f"Migrated {n} upload(s) from index.json to SQLite")

@app.get("/api/v1/health/live")
def health_live() -> dict:
    """Fast liveness probe — no PyTorch/CUDA (used by wait-for-api and load balancers)."""
    return {
        "status": "ok",
        "service": "api",
        "firebase_auth": firebase_enabled(),
    }


app.include_router(router, prefix="/api/v1")
app.include_router(upload_router, prefix="/api/v1/upload", tags=["uploads"])


@app.get("/")
def root():
    p = _settings.platform
    return {
        "platform": p.name,
        "version": p.version,
        "docs": "/docs",
        "health": "/api/v1/health",
        "firebase_auth": firebase_enabled(),
        "database": database_url().split("?")[0],
    }
