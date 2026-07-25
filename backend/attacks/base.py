from abc import ABC, abstractmethod
from dataclasses import dataclass
import numpy as np
import torch.nn as nn
from art.estimators.classification import PyTorchClassifier
from backend.core.config import Settings


@dataclass
class AttackResult:
    """
    Standardized output from every attack.
    The evaluator only ever sees this — never attack internals.
    """
    attack_name: str
    epsilon: float
    adversarial_examples: np.ndarray       # perturbed inputs
    original_examples: np.ndarray          # clean inputs
    original_labels: np.ndarray            # true labels
    adversarial_predictions: np.ndarray    # model preds on adversarial
    clean_predictions: np.ndarray          # model preds on clean


class BaseAttack(ABC):
    """
    Abstract contract for all attacks.
    The pipeline only ever calls attack.run().
    Never references FGSMAttack or PGDAttack directly.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @abstractmethod
    def run(
        self,
        classifier: PyTorchClassifier,
        x: np.ndarray,
        y: np.ndarray,
    ) -> AttackResult:
        """
        Execute the attack.

        Args:
            classifier : ART-wrapped model
            x          : clean inputs as numpy array (N, C, H, W)
            y          : true labels as numpy array (N,)

        Returns:
            AttackResult with all data needed for evaluation and reporting.
        """
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique string identifier e.g. 'fgsm', 'pgd'"""
        ...

    @property
    @abstractmethod
    def epsilon(self) -> float:
        """Perturbation budget used in this attack."""
        ...
