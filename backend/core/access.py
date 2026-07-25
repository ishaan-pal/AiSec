"""Resource ownership checks when Firebase auth is enabled."""

from __future__ import annotations

from fastapi import HTTPException, Request

from backend.core.auth import get_request_user_id
from backend.core.firebase_auth import firebase_enabled
from backend.db.repository import get_job_record, get_upload


def current_user_id(request: Request) -> str | None:
    return get_request_user_id(request)


def _owner_mismatch(row_user_id: str | None, request_user_id: str | None) -> bool:
    if not firebase_enabled() or not request_user_id:
        return False
    if row_user_id is None:
        return True
    return row_user_id != request_user_id


def require_upload(category: str, upload_id: str, request: Request) -> dict:
    uid = current_user_id(request)
    entry = get_upload(category, upload_id)
    if not entry:
        raise HTTPException(status_code=404, detail=f"Upload '{upload_id}' not found.")
    if _owner_mismatch(entry.get("user_id"), uid):
        raise HTTPException(status_code=404, detail=f"Upload '{upload_id}' not found.")
    return entry


def require_job(job_id: str, request: Request) -> dict:
    uid = current_user_id(request)
    row = get_job_record(job_id)
    if not row:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    if _owner_mismatch(row.get("user_id"), uid):
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    return row


def require_evaluate_uploads(
    *,
    request: Request,
    model_id: str | None,
    config_id: str | None,
    dataset_id: str | None,
) -> None:
    if config_id:
        require_upload("configs", config_id, request)
    if model_id:
        require_upload("models", model_id, request)
    if dataset_id:
        require_upload("datasets", dataset_id, request)
