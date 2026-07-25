import os
from celery import Celery

import backend.core.bootstrap_plugins  # noqa: F401

# Redis URL — set REDIS_URL in .env (local: 127.0.0.1, Docker: redis://redis:6379/0)
REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")

celery_app = Celery(
    "ai_security_platform",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=[
        "backend.tasks.evaluation_task",
        "backend.tasks.defense_task",
    ],
)

def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    return int(raw) if raw.isdigit() else default


celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    worker_concurrency=_int_env("AISEC_CELERY_CONCURRENCY", 1),
    worker_prefetch_multiplier=1,
    result_expires=_int_env("AISEC_CELERY_RESULT_EXPIRES", 86400),
    task_soft_time_limit=_int_env("AISEC_TASK_SOFT_TIME_LIMIT", 600),
    task_time_limit=_int_env("AISEC_TASK_TIME_LIMIT", 900),
    timezone="UTC",
    enable_utc=True,
    task_routes={
        "backend.tasks.evaluation_task.*": {"queue": "gpu"},
        "backend.tasks.defense_task.*":    {"queue": "gpu"},
    },
    task_acks_late=True,
    task_reject_on_worker_lost=True,
)
