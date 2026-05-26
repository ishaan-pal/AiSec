from backend.core.celery_app import celery_app
from backend.core.logging_config import get_logger

logger = get_logger(__name__)


@celery_app.task(
    bind=True,
    name="backend.tasks.evaluation_task.run_evaluation",
    max_retries=1,
    default_retry_delay=5,
)
def run_evaluation(
    self,
    num_samples:  int = 256,
    attack_names: list[str] | None = None,
    job_id:       str | None = None,
    model_name:   str | None = None,
    dataset_name: str | None = None,
    model_id:     str | None = None,
    dataset_id:   str | None = None,
    config_id:    str | None = None,
) -> dict:
    """
    Celery task wrapper around EvaluationService.
    Runs on the GPU worker — never on the FastAPI process.
    """
    try:
        # Update state so client can poll progress
        self.update_state(
            state="RUNNING",
            meta={"status": "loading model and dataset", "progress": "0%"}
        )
        celery_job_id = self.request.id
        logger.info(f"[EvaluationTask] Starting | job_id={celery_job_id}")

        from backend.services.evaluation_service import EvaluationService
        service = EvaluationService()

        self.update_state(
            state="RUNNING",
            meta={"status": "running attacks", "progress": "30%"}
        )

        report = service.run_evaluation(
            num_samples=num_samples,
            attack_names=attack_names,
            job_id=celery_job_id,
            model_name=model_name,
            dataset_name=dataset_name,
            model_id=model_id,
            dataset_id=dataset_id,
            config_id=config_id,
        )

        self.update_state(
            state="RUNNING",
            meta={"status": "generating report", "progress": "90%"}
        )

        logger.info(f"[EvaluationTask] Complete | job_id={report['job_id']}")
        from backend.db import update_job
        update_job(
            celery_job_id,
            status="complete",
            report_path=f"reports/report_{celery_job_id}.json",
        )
        return report

    except Exception as exc:
        logger.exception(f"[EvaluationTask] Failed | job_id={self.request.id}")
        from backend.db import update_job
        update_job(self.request.id, status="failed", error_message=str(exc)[:500])
        raise self.retry(exc=exc, countdown=5)
