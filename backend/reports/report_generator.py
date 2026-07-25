import json
import numpy as np
from datetime import datetime, timezone
from backend.core.config import Settings, get_settings
from backend.attacks.base import AttackResult
from backend.evaluators.base import RobustnessMetrics
from backend.core.logging_config import get_logger

logger = get_logger(__name__)


class ReportGenerator:
    def __init__(self, settings: Settings) -> None:
        self.settings    = settings
        self.reports_dir = settings.paths.reports
        self.attacks_dir = settings.paths.generated_attacks
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.attacks_dir.mkdir(parents=True, exist_ok=True)

    def generate(
        self,
        results: list[AttackResult],
        metrics: list[RobustnessMetrics],
        job_id: str | None = None,
    ) -> dict:
        if not job_id:
            raise ValueError("job_id is required (use Celery task id).")

        platform = get_settings().platform
        timestamp = datetime.now(timezone.utc).isoformat()
        saved_samples = {}
        for result in results:
            paths = self._save_adversarial_samples(result, job_id)
            saved_samples[result.attack_name] = paths

        report = {
            "job_id": job_id,
            "celery_job_id": job_id,
            "timestamp": timestamp,
            "platform": platform.name,
            "version": platform.version,
            "config": {
                "model": self.settings.model.name,
                "dataset": self.settings.dataset.name,
                "framework": self.settings.model.framework,
                "task": self.settings.model.task,
                "modality": self.settings.model.modality,
                "attacks": self.settings.attack.enabled,
            },
            "summary": self._build_summary(metrics),
            "attacks": [
                self._build_attack_section(result, metric, saved_samples)
                for result, metric in zip(results, metrics)
            ],
        }

        report_path = self.reports_dir / f"report_{job_id}.json"
        with open(report_path, "w") as f:
            json.dump(report, f, indent=2)

        logger.info(f"Report saved → {report_path}")
        return report

    def _build_summary(self, metrics: list[RobustnessMetrics]) -> dict:
        severity_order = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
        overall = max(metrics, key=lambda m: severity_order.index(m.vulnerability_score))
        return {
            "overall_vulnerability": overall.vulnerability_score,
            "num_attacks_run":       len(metrics),
            "total_samples":         metrics[0].total_samples if metrics else 0,
            "worst_attack":          overall.attack_name,
            "clean_accuracy":        metrics[0].clean_accuracy if metrics else 0.0,
        }

    def _build_attack_section(
        self, result: AttackResult, metric: RobustnessMetrics, saved_samples: dict
    ) -> dict:
        return {
            "attack":                    metric.attack_name,
            "epsilon":                   metric.epsilon,
            "clean_accuracy":            metric.clean_accuracy,
            "adversarial_accuracy":      metric.adversarial_accuracy,
            "attack_success_rate":       metric.attack_success_rate,
            "vulnerability_score":       metric.vulnerability_score,
            "total_samples":             metric.total_samples,
            "misclassified_clean":       metric.misclassified_clean,
            "misclassified_adversarial": metric.misclassified_adversarial,
            # Relative paths only — portable across machines
            "saved_samples": saved_samples.get(result.attack_name, []),
            "extra":         metric.extra,
        }

    def _save_adversarial_samples(
        self, result: AttackResult, job_id: str, num_samples: int = 16
    ) -> list[dict]:
        try:
            from PIL import Image
            pil_available = True
        except ImportError:
            pil_available = False

        attack_dir = self.attacks_dir / job_id / result.attack_name
        attack_dir.mkdir(parents=True, exist_ok=True)

        fooled_mask = (
            (result.adversarial_predictions != result.original_labels) &
            (result.clean_predictions       == result.original_labels)
        )
        fooled_indices = np.where(fooled_mask)[0][:num_samples]

        saved = []
        for i, idx in enumerate(fooled_indices):
            x_orig = result.original_examples[idx]
            x_adv  = result.adversarial_examples[idx]
            y_true = int(result.original_labels[idx])
            y_adv  = int(result.adversarial_predictions[idx])

            np.save(attack_dir / f"sample_{i:03d}_original.npy",     x_orig)
            np.save(attack_dir / f"sample_{i:03d}_adversarial.npy",  x_adv)
            np.save(attack_dir / f"sample_{i:03d}_diff.npy", np.abs(x_adv - x_orig))

            entry: dict = {
                "index":             int(idx),
                "true_label":        y_true,
                "adversarial_label": y_adv,
                "original_npy":      f"generated_attacks/{job_id}/{result.attack_name}/sample_{i:03d}_original.npy",
                "adversarial_npy":   f"generated_attacks/{job_id}/{result.attack_name}/sample_{i:03d}_adversarial.npy",
                "diff_npy":          f"generated_attacks/{job_id}/{result.attack_name}/sample_{i:03d}_diff.npy",
            }

            if pil_available:
                self._tensor_to_pil(x_orig).save(attack_dir / f"sample_{i:03d}_original.png")
                self._tensor_to_pil(x_adv).save( attack_dir / f"sample_{i:03d}_adversarial.png")
                self._tensor_to_pil(np.abs(x_adv - x_orig) * 10).save(attack_dir / f"sample_{i:03d}_diff.png")
                entry["original_png"]    = f"generated_attacks/{job_id}/{result.attack_name}/sample_{i:03d}_original.png"
                entry["adversarial_png"] = f"generated_attacks/{job_id}/{result.attack_name}/sample_{i:03d}_adversarial.png"
                entry["diff_png"]        = f"generated_attacks/{job_id}/{result.attack_name}/sample_{i:03d}_diff.png"

            saved.append(entry)

        logger.info(f"{result.attack_name.upper()} — saved {len(saved)} adversarial samples → {attack_dir}")
        return saved

    @staticmethod
    def _tensor_to_pil(x: np.ndarray):
        from PIL import Image
        x = np.clip(x, 0, 1)
        x = (x * 255).astype(np.uint8)
        if x.shape[0] == 1:
            return Image.fromarray(x[0], mode="L")
        return Image.fromarray(x.transpose(1, 2, 0), mode="RGB")
