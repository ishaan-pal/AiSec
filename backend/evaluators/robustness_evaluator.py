import numpy as np
from backend.core.registry import evaluator_registry
from backend.attacks.base import AttackResult
from backend.evaluators.base import BaseEvaluator, RobustnessMetrics


@evaluator_registry.register("robustness")
class RobustnessEvaluator(BaseEvaluator):
    """
    Computes standardized robustness metrics from any AttackResult.
    Receives only the AttackResult dataclass — never touches models or data directly.
    """

    def evaluate(self, result: AttackResult) -> RobustnessMetrics:
        y_true      = result.original_labels
        clean_preds = result.clean_predictions
        adv_preds   = result.adversarial_predictions
        total       = len(y_true)

        clean_correct       = int(np.sum(clean_preds == y_true))
        adv_correct         = int(np.sum(adv_preds   == y_true))
        misclassified_clean = total - clean_correct
        misclassified_adv   = total - adv_correct

        clean_accuracy      = clean_correct / total
        adversarial_accuracy= adv_correct   / total
        attack_success_rate = misclassified_adv / total

        vulnerability_score = self._score_vulnerability(
            clean_accuracy, adversarial_accuracy
        )

        metrics = RobustnessMetrics(
            attack_name=result.attack_name,
            epsilon=result.epsilon,
            clean_accuracy=round(clean_accuracy, 4),
            adversarial_accuracy=round(adversarial_accuracy, 4),
            attack_success_rate=round(attack_success_rate, 4),
            vulnerability_score=vulnerability_score,
            total_samples=total,
            misclassified_clean=misclassified_clean,
            misclassified_adversarial=misclassified_adv,
        )

        print(f"[Evaluator] {result.attack_name.upper()} results")
        print(f"  Clean accuracy       : {clean_accuracy:.2%}")
        print(f"  Adversarial accuracy : {adversarial_accuracy:.2%}")
        print(f"  Attack success rate  : {attack_success_rate:.2%}")
        print(f"  Vulnerability        : {vulnerability_score}")

        return metrics
