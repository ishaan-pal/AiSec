from backend.core.config import Settings
from backend.core.logging_config import get_logger
from backend.core.pipeline import (
    create_adapter,
    create_attack,
    create_dataset_loader,
    create_evaluator,
)
from backend.core.sampling import collect_samples
from backend.attacks.base import AttackResult
from backend.evaluators.base import RobustnessMetrics
from backend.reports.report_generator import ReportGenerator
from backend.services.settings_builder import build_settings
from backend.services.settings_resolver import build_settings_from_uploads

logger = get_logger(__name__)


class EvaluationService:
    """Orchestrates adversarial evaluation via registry-based pipeline."""

    def run_evaluation(
        self,
        num_samples: int = 256,
        attack_names: list[str] | None = None,
        job_id: str | None = None,
        model_name: str | None = None,
        dataset_name: str | None = None,
        model_id: str | None = None,
        dataset_id: str | None = None,
        config_id: str | None = None,
    ) -> dict:
        if model_id or dataset_id or config_id:
            settings = build_settings_from_uploads(
                model_id, dataset_id, config_id, attack_names
            )
        else:
            settings = build_settings(
                model_name=model_name,
                dataset_name=dataset_name,
                attack_names=attack_names,
            )

        _, test_loader = create_dataset_loader(settings).load()
        x, y = collect_samples(test_loader, num_samples)

        adapter = create_adapter(settings)
        adapter.load_model()
        classifier = adapter.get_art_classifier()

        evaluator = create_evaluator(settings)
        reporter = ReportGenerator(settings)

        all_results: list[AttackResult] = []
        all_metrics: list[RobustnessMetrics] = []

        for attack_name in settings.attack.enabled:
            attack = create_attack(settings, attack_name)
            result = attack.run(classifier, x, y)
            metrics = evaluator.evaluate(result)
            all_results.append(result)
            all_metrics.append(metrics)

        return reporter.generate(all_results, all_metrics, job_id=job_id)
