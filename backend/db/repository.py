"""Database repository — source of truth for uploads and jobs (not JSON / Redis)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import select, func

from backend.db.models import Base, UploadRecord, JobRecord
from backend.db.session import get_db_session, get_engine


def _migrate_legacy_columns() -> None:
    """Add columns introduced after first SQLite deploy."""
    from sqlalchemy import inspect, text

    engine = get_engine()
    insp = inspect(engine)
    with engine.connect() as conn:
        if insp.has_table("uploads") and "user_id" not in [c["name"] for c in insp.get_columns("uploads")]:
            conn.execute(text("ALTER TABLE uploads ADD COLUMN user_id VARCHAR(128)"))
            conn.commit()
        if insp.has_table("jobs") and "user_id" not in [c["name"] for c in insp.get_columns("jobs")]:
            conn.execute(text("ALTER TABLE jobs ADD COLUMN user_id VARCHAR(128)"))
            conn.commit()


def init_db() -> None:
    Base.metadata.create_all(bind=get_engine())
    _migrate_legacy_columns()


def _parse_dt(value: str | None) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return datetime.now(timezone.utc)


def migrate_index_json(index_path: Path) -> int:
    """One-time import from legacy uploads/index.json."""
    if not index_path.is_file():
        return 0
    with open(index_path) as f:
        index = json.load(f)
    imported = 0
    with get_db_session() as session:
        for category in ("models", "datasets", "configs"):
            for uid, entry in (index.get(category) or {}).items():
                exists = session.get(UploadRecord, (uid, category))
                if exists:
                    continue
                meta = {
                    k: v
                    for k, v in entry.items()
                    if k not in ("id", "path", "filename", "size_bytes", "uploaded_at")
                }
                uploaded_at = entry.get("uploaded_at")
                session.add(
                    UploadRecord(
                        id=uid,
                        category=category,
                        filename=entry.get("filename"),
                        size_bytes=entry.get("size_bytes"),
                        path=entry.get("path", ""),
                        meta_json=json.dumps(meta) if meta else None,
                        uploaded_at=_parse_dt(uploaded_at),
                    )
                )
                imported += 1
        session.commit()
    return imported


def record_upload(category: str, entry: dict, user_id: str | None = None) -> None:
    uid = entry["id"]
    meta = {
        k: v
        for k, v in entry.items()
        if k not in ("id", "path", "filename", "size_bytes", "uploaded_at", "type")
    }
    uploaded_at = entry.get("uploaded_at")
    ts = _parse_dt(uploaded_at)
    with get_db_session() as session:
        row = session.get(UploadRecord, (uid, category))
        if row:
            row.filename = entry.get("filename")
            row.size_bytes = entry.get("size_bytes")
            row.path = entry.get("path", "")
            row.meta_json = json.dumps(meta) if meta else None
            row.uploaded_at = ts
            if user_id:
                row.user_id = user_id
        else:
            session.add(
                UploadRecord(
                    id=uid,
                    category=category,
                    user_id=user_id,
                    filename=entry.get("filename"),
                    size_bytes=entry.get("size_bytes"),
                    path=entry.get("path", ""),
                    meta_json=json.dumps(meta) if meta else None,
                    uploaded_at=ts,
                )
            )
        session.commit()


def get_upload(category: str, upload_id: str) -> dict | None:
    with get_db_session() as session:
        row = session.get(UploadRecord, (upload_id, category))
        if not row:
            return None
        return _upload_to_dict(row)


def get_job_record(job_id: str) -> dict | None:
    with get_db_session() as session:
        row = session.get(JobRecord, job_id)
        if not row:
            return None
        return _job_to_dict(row)


def list_uploads_db(user_id: str | None = None) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {"models": [], "datasets": [], "configs": []}
    with get_db_session() as session:
        q = select(UploadRecord).order_by(UploadRecord.uploaded_at.desc())
        if user_id:
            q = q.where(UploadRecord.user_id == user_id)
        for row in session.scalars(q).all():
            if row.category in out:
                out[row.category].append(_upload_to_dict(row))
    return out


def list_uploads_response(user_id: str | None = None) -> dict:
    data = list_uploads_db(user_id)
    total = len(data["models"]) + len(data["datasets"]) + len(data["configs"])
    return {**data, "total": total}


def _upload_to_dict(row: UploadRecord) -> dict:
    meta = json.loads(row.meta_json or "{}")
    return {
        "id": row.id,
        "user_id": row.user_id,
        "type": row.category.rstrip("s") if row.category.endswith("s") else row.category,
        "filename": row.filename,
        "size_bytes": row.size_bytes,
        "path": row.path,
        "uploaded_at": row.uploaded_at.isoformat() if row.uploaded_at else None,
        **meta,
    }


def create_job(
    job_id: str,
    job_type: str,
    *,
    user_id: str | None = None,
    model_id: str | None = None,
    dataset_id: str | None = None,
    config_id: str | None = None,
    meta: dict | None = None,
) -> None:
    with get_db_session() as session:
        if session.get(JobRecord, job_id):
            return
        session.add(
            JobRecord(
                job_id=job_id,
                user_id=user_id,
                job_type=job_type,
                status="queued",
                model_id=model_id,
                dataset_id=dataset_id,
                config_id=config_id,
                meta_json=json.dumps(meta or {}),
            )
        )
        session.commit()


def update_job(
    job_id: str,
    *,
    status: str | None = None,
    report_path: str | None = None,
    artifact_path: str | None = None,
    error_message: str | None = None,
) -> None:
    with get_db_session() as session:
        row = session.get(JobRecord, job_id)
        if not row:
            return
        if status is not None:
            row.status = status
        if report_path is not None:
            row.report_path = report_path
        if artifact_path is not None:
            row.artifact_path = artifact_path
        if error_message is not None:
            row.error_message = error_message
        if status in ("complete", "failed"):
            row.completed_at = datetime.now(timezone.utc)
        session.commit()


def list_jobs_db(
    job_type: str | None = None,
    user_id: str | None = None,
    limit: int = 100,
) -> list[dict]:
    with get_db_session() as session:
        q = select(JobRecord).order_by(JobRecord.created_at.desc()).limit(limit)
        if job_type:
            q = q.where(JobRecord.job_type == job_type)
        if user_id:
            q = q.where(JobRecord.user_id == user_id)
        return [_job_to_dict(r) for r in session.scalars(q).all()]


def platform_stats(user_id: str | None = None) -> dict[str, Any]:
    with get_db_session() as session:
        job_filters = []
        upload_filters = []
        if user_id:
            job_filters.append(JobRecord.user_id == user_id)
            upload_filters.append(UploadRecord.user_id == user_id)

        def _count_jobs(*statuses: str) -> int:
            q = select(func.count()).select_from(JobRecord)
            for f in job_filters:
                q = q.where(f)
            if statuses:
                q = q.where(JobRecord.status.in_(statuses))
            return session.scalar(q) or 0

        uploads_q = select(func.count()).select_from(UploadRecord)
        for f in upload_filters:
            uploads_q = uploads_q.where(f)

        return {
            "jobs_total": _count_jobs(),
            "uploads_total": session.scalar(uploads_q) or 0,
            "jobs_complete": _count_jobs("complete"),
            "jobs_failed": _count_jobs("failed"),
            "jobs_running": _count_jobs("queued", "running"),
        }


def list_report_job_ids(user_id: str | None = None, limit: int = 200) -> list[str]:
    """Report IDs the caller is allowed to see (evaluate jobs with on-disk reports)."""
    from backend.core.config import get_settings, resolve_data_path

    reports_dir = resolve_data_path(get_settings().paths.reports)
    if not reports_dir.is_dir():
        return []

    if not user_id:
        return [
            p.stem.replace("report_", "")
            for p in sorted(reports_dir.glob("report_*.json"), reverse=True)[:limit]
        ]

    allowed: list[str] = []
    with get_db_session() as session:
        rows = session.scalars(
            select(JobRecord.job_id)
            .where(JobRecord.user_id == user_id, JobRecord.job_type == "evaluate")
            .order_by(JobRecord.created_at.desc())
            .limit(limit)
        ).all()
        for job_id in rows:
            if (reports_dir / f"report_{job_id}.json").is_file():
                allowed.append(job_id)
    return allowed


def _job_to_dict(row: JobRecord) -> dict:
    return {
        "job_id": row.job_id,
        "user_id": row.user_id,
        "job_type": row.job_type,
        "status": row.status,
        "model_id": row.model_id,
        "dataset_id": row.dataset_id,
        "config_id": row.config_id,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "completed_at": row.completed_at.isoformat() if row.completed_at else None,
        "report_path": row.report_path,
        "artifact_path": row.artifact_path,
        "error_message": row.error_message,
        "meta_json": row.meta_json,
    }
