import json
import torch
from pathlib import Path
from datetime import datetime, timezone

from backend.core.config import Settings, get_settings
from backend.core.logging_config import get_logger
from backend.core.pipeline import (
    create_adapter,
    create_attack,
    create_dataset_loader,
    create_defense,
    create_evaluator,
)
from backend.core.sampling import collect_samples
from backend.evaluators.base import RobustnessMetrics
from backend.services.settings_builder import build_settings
from backend.services.settings_resolver import build_settings_from_uploads

logger = get_logger(__name__)


class DefenseService:
    """Orchestrates defense (hardening) via registry-based pipeline."""

    def run_defense(
        self,
        attack_name: str = "pgd",
        num_samples: int = 512,
        nb_epochs: int = 10,
        job_id: str | None = None,
        defense_name: str | None = None,
        model_name: str | None = None,
        dataset_name: str | None = None,
        model_id: str | None = None,
        dataset_id: str | None = None,
        config_id: str | None = None,
    ) -> dict:
        if not job_id:
            raise ValueError("job_id is required (use Celery task id).")

        if model_id or dataset_id or config_id:
            settings = build_settings_from_uploads(
                model_id, dataset_id, config_id, None
            )
        else:
            settings = build_settings(
                model_name=model_name,
                dataset_name=dataset_name,
            )

        train_loader, test_loader = create_dataset_loader(settings).load()
        x_test, y_test = collect_samples(test_loader, num_samples)
        x_train, y_train = collect_samples(train_loader, num_samples)

        adapter = create_adapter(settings)
        adapter.load_model()
        classifier = adapter.get_art_classifier()
        evaluator = create_evaluator(settings)

        logger.info("[DefenseService] Evaluating BEFORE defense...")
        attack = create_attack(settings, attack_name)
        result_before = attack.run(classifier, x_test, y_test)
        metrics_before = evaluator.evaluate(result_before)

        logger.info("[DefenseService] Applying defense...")
        defense = create_defense(settings, defense_name)
        defense.run(
            classifier=classifier,
            x_train=x_train,
            y_train=y_train,
            nb_epochs=nb_epochs,
        )

        logger.info("[DefenseService] Evaluating AFTER defense...")
        result_after = attack.run(classifier, x_test, y_test)
        metrics_after = evaluator.evaluate(result_after)

        hardened_path = self._save_hardened_model(classifier, settings, job_id)
        report = self._build_report(
            job_id,
            settings,
            attack_name,
            defense_name or settings.pipeline.defense_key,
            nb_epochs,
            metrics_before,
            metrics_after,
            hardened_path,
        )

        report_path = settings.paths.reports / f"defense_{job_id}.json"
        settings.paths.reports.mkdir(parents=True, exist_ok=True)
        with open(report_path, "w") as f:
            json.dump(report, f, indent=2)

        logger.info(f"[DefenseService] Defense report saved → {report_path}")
        return report

    @staticmethod
    def _save_hardened_model(classifier, settings: Settings, job_id: str) -> Path:
        save_dir = settings.paths.trained_models
        save_dir.mkdir(parents=True, exist_ok=True)
        path = save_dir / f"{settings.model.name}_{settings.dataset.name}_hardened_{job_id}.pth"
        torch.save(classifier.model.state_dict(), path)
        logger.info(f"[DefenseService] Hardened model saved → {path}")
        return path

    @staticmethod
    def _build_report(
        job_id: str,
        settings: Settings,
        attack_name: str,
        defense_name: str,
        nb_epochs: int,
        before: RobustnessMetrics,
        after: RobustnessMetrics,
        hardened_path: Path,
    ) -> dict:
        platform = get_settings().platform
        robustness_gain = round(
            after.adversarial_accuracy - before.adversarial_accuracy, 4
        )
        return {
            "job_id": job_id,
            "celery_job_id": job_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "platform": platform.name,
            "version": platform.version,
            "type": "defense_report",
            "config": {
                "model": settings.model.name,
                "dataset": settings.dataset.name,
                "framework": settings.model.framework,
                "task": settings.model.task,
                "modality": settings.model.modality,
                "attack_used": attack_name,
                "defense_used": defense_name,
                "epochs_trained": nb_epochs,
            },
            "hardened_model_path": str(hardened_path),
            "comparison": {
                "clean_accuracy_before": before.clean_accuracy,
                "clean_accuracy_after": after.clean_accuracy,
                "adversarial_accuracy_before": before.adversarial_accuracy,
                "adversarial_accuracy_after": after.adversarial_accuracy,
                "attack_success_rate_before": before.attack_success_rate,
                "attack_success_rate_after": after.attack_success_rate,
                "vulnerability_before": before.vulnerability_score,
                "vulnerability_after": after.vulnerability_score,
                "robustness_gain": robustness_gain,
            },
        }
