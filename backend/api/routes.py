import json
import re
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from celery.result import AsyncResult

from backend.schemas.evaluate import (
    EvaluateRequest, EvaluateResponse, ReportResponse,
    HealthResponse, PlatformStatsResponse, AttackSummary, ReportSummary,
)
from backend.core.auth import get_request_user_id
from backend.core.access import require_evaluate_uploads, require_job
from backend.core.firebase_auth import firebase_enabled
from backend.schemas.defend import DefendRequest, DefendResponse, BeforeAfter
from backend.schemas.job import JobQueued, JobStatus
from backend.core.registry import (
    attack_registry, adapter_registry,
    loader_registry, evaluator_registry, defense_registry,
)
from backend.core.celery_app import celery_app
from backend.core.config import get_settings, resolve_data_path, project_root
from backend.core.logging_config import get_logger
from backend.db import (
    create_job,
    update_job,
    list_jobs_db,
    list_report_job_ids,
    platform_stats as db_platform_stats,
)
from backend.db.session import database_url

logger = get_logger(__name__)
router = APIRouter()

JOB_ID_PATTERN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_\-]{5,127}$")


def _validate_job_id(job_id: str) -> None:
    if ".." in job_id or "/" in job_id or "\\" in job_id:
        raise HTTPException(status_code=400, detail="Invalid job_id format.")
    if not JOB_ID_PATTERN.match(job_id):
        raise HTTPException(status_code=400, detail="Invalid job_id format.")


# ── Health ───────────────────────────────────────────────────────

@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    # Do not call torch.cuda.* here — concurrent GPU use by the Celery worker can
    # segfault the API process on some WSL + driver setups.
    pytorch_version = "unknown"
    try:
        import torch

        pytorch_version = torch.__version__
    except Exception:
        pass
    return HealthResponse(
        status="ok",
        pytorch_version=pytorch_version,
        cuda_available=False,
        gpu=None,
        vram_gb=None,
        registered={
            "loaders":    loader_registry.available(),
            "adapters":   adapter_registry.available(),
            "attacks":    attack_registry.available(),
            "evaluators": evaluator_registry.available(),
            "defenses":   defense_registry.available(),
        },
        firebase_auth=firebase_enabled(),
    )


@router.get("/stats", response_model=PlatformStatsResponse)
def platform_stats(request: Request) -> PlatformStatsResponse:
    """Persisted job/upload counts from database (SQLite or PostgreSQL)."""
    uid = get_request_user_id(request)
    stats = db_platform_stats(uid)
    return PlatformStatsResponse(
        firebase_auth=firebase_enabled(),
        database=database_url().split("?")[0],
        **stats,
    )


# ── Red Team ─────────────────────────────────────────────────────

@router.post("/evaluate", response_model=JobQueued)
async def evaluate(req: EvaluateRequest, request: Request) -> JobQueued:
    """
    Submit adversarial evaluation job.
    Returns immediately with job_id — poll /job/{job_id} for results.
    """
    from backend.tasks.evaluation_task import run_evaluation
    logger.info(f"Queuing evaluation | samples={req.num_samples}")

    require_evaluate_uploads(
        request=request,
        model_id=req.model_id,
        config_id=req.config_id,
        dataset_id=req.dataset_id,
    )

    settings = get_settings()
    task = run_evaluation.apply_async(
        kwargs=dict(
            num_samples=req.num_samples,
            attack_names=req.attacks,
            model_name=req.model_name,
            dataset_name=req.dataset_name,
            model_id=req.model_id,
            dataset_id=req.dataset_id,
            config_id=req.config_id,
        ),
        queue=settings.pipeline.celery_queue,
    )
    create_job(
        task.id,
        "evaluate",
        user_id=get_request_user_id(request),
        model_id=req.model_id,
        dataset_id=req.dataset_id,
        config_id=req.config_id,
    )
    return JobQueued(job_id=task.id)


# ── Blue Team ────────────────────────────────────────────────────

@router.post("/defend", response_model=JobQueued)
async def defend(req: DefendRequest, request: Request) -> JobQueued:
    """
    Submit adversarial defense job.
    Returns immediately with job_id — poll /job/{job_id} for results.
    """
    from backend.tasks.defense_task import run_defense
    logger.info(f"Queuing defense | attack={req.attack_name} epochs={req.nb_epochs}")

    require_evaluate_uploads(
        request=request,
        model_id=req.model_id,
        config_id=req.config_id,
        dataset_id=req.dataset_id,
    )

    settings = get_settings()
    task = run_defense.apply_async(
        kwargs=dict(
            attack_name=req.attack_name,
            num_samples=req.num_samples,
            nb_epochs=req.nb_epochs,
            defense_name=req.defense_name,
            model_id=req.model_id,
            dataset_id=req.dataset_id,
            config_id=req.config_id,
        ),
        queue=settings.pipeline.celery_queue,
    )
    create_job(
        task.id,
        "defend",
        user_id=get_request_user_id(request),
        model_id=req.model_id,
        dataset_id=req.dataset_id,
        config_id=req.config_id,
    )
    return JobQueued(job_id=task.id)


# ── Job Status ───────────────────────────────────────────────────

@router.get("/job/{job_id}", response_model=JobStatus)
def get_job_status(job_id: str, request: Request) -> JobStatus:
    """
    Poll job status.
    status: queued | running | complete | failed
    result is populated only when status=complete.
    """
    _validate_job_id(job_id)
    require_job(job_id, request)
    result = AsyncResult(job_id, app=celery_app)
    state  = result.state

    if state == "PENDING":
        return JobStatus(job_id=job_id, status="queued",
                         message="Job is waiting in queue.")

    elif state == "RUNNING":
        meta = result.info or {}
        return JobStatus(
            job_id=job_id,
            status="running",
            progress=meta.get("progress"),
            message=meta.get("status"),
        )

    elif state == "SUCCESS":
        return JobStatus(
            job_id=job_id,
            status="complete",
            progress="100%",
            result=result.result,
        )

    elif state in ("FAILURE", "REVOKED"):
        return JobStatus(
            job_id=job_id,
            status="failed",
            message=str(result.info),
        )

    else:
        return JobStatus(job_id=job_id, status=state.lower())


def _load_defense_report_from_celery(job_id: str) -> dict | None:
    result = AsyncResult(job_id, app=celery_app)
    if result.state != "SUCCESS":
        return None
    report = result.result
    if isinstance(report, dict) and (
        report.get("type") == "defense_report"
        or report.get("hardened_model_path")
    ):
        return report
    return None


def _load_defense_report_from_disk(job_id: str) -> dict | None:
    reports_dir = resolve_data_path(get_settings().paths.reports)
    direct = reports_dir / f"defense_{job_id}.json"
    if direct.is_file():
        with open(direct) as f:
            return json.load(f)
    if not reports_dir.is_dir():
        return None
    for path in sorted(reports_dir.glob("defense_*.json"), reverse=True):
        try:
            with open(path) as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError):
            continue
        if data.get("celery_job_id") == job_id:
            return data
    return None


def _get_defense_report(job_id: str) -> dict:
    _validate_job_id(job_id)
    report = _load_defense_report_from_celery(job_id)
    if report is None:
        report = _load_defense_report_from_disk(job_id)
    if report is None:
        celery = AsyncResult(job_id, app=celery_app)
        if celery.state in ("PENDING", "STARTED", "RUNNING", "RETRY"):
            raise HTTPException(
                status_code=409,
                detail="Job is not complete yet. Poll /job/{job_id} until status=complete.",
            )
        raise HTTPException(
            status_code=404,
            detail="Defense report not found. Re-run Blue Team defense if this job is old.",
        )
    return report


def _find_hardened_model_path(job_id: str, report: dict) -> Path:
    models_dir = resolve_data_path(get_settings().paths.trained_models)
    models_dir.mkdir(parents=True, exist_ok=True)
    root = project_root()

    candidates: list[Path] = []
    raw = report.get("hardened_model_path")
    if raw:
        p = Path(raw)
        candidates.extend([
            resolve_data_path(p),
            models_dir / p.name,
            root / p,
        ])

    for suffix_id in {job_id, report.get("job_id"), report.get("celery_job_id")}:
        if suffix_id:
            candidates.extend(models_dir.glob(f"*_hardened_{suffix_id}.pth"))
            # Celery UUID in report job_id — also match short id suffix in filename
            if len(str(suffix_id)) > 12:
                short = str(suffix_id).replace("-", "")[:8]
                candidates.extend(models_dir.glob(f"*_hardened_{short}.pth"))

    seen: set[str] = set()
    for candidate in candidates:
        key = str(candidate)
        if key in seen:
            continue
        seen.add(key)
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if resolved.is_file():
            return resolved

    raise HTTPException(
        status_code=404,
        detail=(
            "Hardened model file not found on disk. "
            f"Expected under {models_dir}. Re-run Blue Team defense."
        ),
    )


def _hardened_model_response(job_id: str, request: Request) -> FileResponse:
    require_job(job_id, request)
    report = _get_defense_report(job_id)
    path = _find_hardened_model_path(job_id, report)
    logger.info(f"Downloading hardened model | job_id={job_id} path={path}")
    return FileResponse(
        path,
        media_type="application/octet-stream",
        filename=path.name,
    )


def _defense_report_response(job_id: str, request: Request) -> JSONResponse:
    require_job(job_id, request)
    report = _get_defense_report(job_id)
    filename = f"defense_report_{report.get('job_id', job_id)}.json"
    logger.info(f"Downloading defense report | job_id={job_id}")
    return JSONResponse(
        content=report,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/download/model/{job_id}")
def download_model(job_id: str, request: Request) -> FileResponse:
    """Stream the hardened model file for a completed defense job."""
    _validate_job_id(job_id)
    return _hardened_model_response(job_id, request)


@router.get("/job/{job_id}/download/hardened-model")
def download_hardened_model(job_id: str, request: Request) -> FileResponse:
    """Download the hardened .pth produced by a completed defense job."""
    _validate_job_id(job_id)
    return _hardened_model_response(job_id, request)


@router.get("/job/{job_id}/download/defense-report")
def download_defense_report(job_id: str, request: Request) -> JSONResponse:
    """Download the full defense report JSON for a completed defense job."""
    _validate_job_id(job_id)
    return _defense_report_response(job_id, request)


@router.get("/job/{job_id}/hardened-model")
def download_hardened_model_alias(job_id: str, request: Request) -> FileResponse:
    _validate_job_id(job_id)
    return _hardened_model_response(job_id, request)


@router.get("/job/{job_id}/defense-report")
def download_defense_report_alias(job_id: str, request: Request) -> JSONResponse:
    _validate_job_id(job_id)
    return _defense_report_response(job_id, request)


# ── Reports ──────────────────────────────────────────────────────

@router.get("/report/{job_id}", response_model=ReportResponse)
def get_report(job_id: str, request: Request) -> ReportResponse:
    _validate_job_id(job_id)
    require_job(job_id, request)
    reports_dir = resolve_data_path(get_settings().paths.reports)
    report_path = reports_dir / f"report_{job_id}.json"
    if not report_path.exists():
        raise HTTPException(status_code=404, detail=f"Report '{job_id}' not found.")
    with open(report_path) as f:
        report = json.load(f)
    return ReportResponse(
        job_id=report["job_id"],
        timestamp=report["timestamp"],
        config=report["config"],
        summary=ReportSummary(**report["summary"]),
        attacks=report["attacks"],
    )


@router.get("/jobs")
def list_jobs(request: Request, limit: int = 50) -> list[dict]:
    """List persisted jobs from database (survives Redis expiry and restarts)."""
    return list_jobs_db(user_id=get_request_user_id(request), limit=min(limit, 200))


@router.get("/reports", response_model=list[str])
def list_reports(request: Request, limit: int = 200) -> list[str]:
    return list_report_job_ids(
        user_id=get_request_user_id(request),
        limit=min(limit, 500),
    )


# ── Registry Info ────────────────────────────────────────────────

@router.get("/attacks", response_model=list[str])
def list_attacks() -> list[str]:
    return attack_registry.available()


@router.get("/defenses", response_model=list[str])
def list_defenses() -> list[str]:
    return defense_registry.available()
