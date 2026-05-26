from backend.core.celery_app import celery_app
from backend.core.logging_config import get_logger

logger = get_logger(__name__)


@celery_app.task(
    bind=True,
    name="backend.tasks.defense_task.run_defense",
    max_retries=1,
    default_retry_delay=5,
)
def run_defense(
    self,
    attack_name:  str = "pgd",
    num_samples:  int = 512,
    nb_epochs:    int = 10,
    job_id:       str | None = None,
    model_name:   str | None = None,
    dataset_name: str | None = None,
    model_id:     str | None = None,
    dataset_id:   str | None = None,
    config_id:    str | None = None,
    defense_name: str | None = None,
) -> dict:
    """
    Celery task wrapper around DefenseService.
    Runs on the GPU worker — never on the FastAPI process.
    """
    try:
        self.update_state(
            state="RUNNING",
            meta={"status": "loading model and dataset", "progress": "0%"}
        )
        celery_job_id = self.request.id
        logger.info(f"[DefenseTask] Starting | job_id={celery_job_id}")

        from backend.services.defense_service import DefenseService
        service = DefenseService()

        self.update_state(
            state="RUNNING",
            meta={"status": "evaluating before defense", "progress": "20%"}
        )

        report = service.run_defense(
            attack_name=attack_name,
            num_samples=num_samples,
            nb_epochs=nb_epochs,
            job_id=celery_job_id,
            defense_name=defense_name,
            model_name=model_name,
            dataset_name=dataset_name,
            model_id=model_id,
            dataset_id=dataset_id,
            config_id=config_id,
        )

        self.update_state(
            state="RUNNING",
            meta={"status": "generating report", "progress": "95%"}
        )

        logger.info(f"[DefenseTask] Complete | job_id={report['job_id']}")
        from backend.db import update_job
        update_job(
            celery_job_id,
            status="complete",
            report_path=report.get("report_path") or f"reports/defense_{celery_job_id}.json",
            artifact_path=report.get("hardened_model_path"),
        )
        return report

    except Exception as exc:
        logger.exception(f"[DefenseTask] Failed | job_id={self.request.id}")
        from backend.db import update_job
        update_job(self.request.id, status="failed", error_message=str(exc)[:500])
        raise self.retry(exc=exc, countdown=5)
