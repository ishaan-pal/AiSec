from abc import ABC, abstractmethod
from dataclasses import dataclass, field
import numpy as np
from backend.attacks.base import AttackResult


@dataclass
class RobustnessMetrics:
    """
    Standardized metrics output from every evaluator.
    Feeds directly into the report generator.
    """
    attack_name: str
    epsilon: float
    clean_accuracy: float
    adversarial_accuracy: float
    attack_success_rate: float
    vulnerability_score: str              # LOW / MEDIUM / HIGH / CRITICAL
    total_samples: int
    misclassified_clean: int
    misclassified_adversarial: int
    extra: dict = field(default_factory=dict)  # extensible for future metrics


class BaseEvaluator(ABC):
    """
    Abstract contract for all evaluators.
    Receives an AttackResult, returns RobustnessMetrics.
    """

    @abstractmethod
    def evaluate(self, result: AttackResult) -> RobustnessMetrics:
        """
        Compute robustness metrics from an attack result.

        Args:
            result: standardized AttackResult from any attack

        Returns:
            RobustnessMetrics ready for reporting
        """
        ...

    @staticmethod
    def _score_vulnerability(
        clean_acc: float,
        adv_acc: float,
    ) -> str:
        """
        Derive a human-readable vulnerability label
        from the accuracy drop under attack.
        Thresholds can be tuned in future without changing the interface.
        """
        drop = clean_acc - adv_acc
        if drop < 0.10:
            return "LOW"
        elif drop < 0.30:
            return "MEDIUM"
        elif drop < 0.60:
            return "HIGH"
        else:
            return "CRITICAL"
