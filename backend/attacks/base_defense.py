from abc import ABC, abstractmethod
from dataclasses import dataclass
from art.estimators.classification import PyTorchClassifier
from backend.core.config import Settings


@dataclass
class DefenseResult:
    """
    Standardized output from every defense.
    Contains the hardened classifier and training metadata.
    """
    defense_name:      str
    epochs_trained:    int
    hardened_classifier: PyTorchClassifier


class BaseDefense(ABC):
    """
    Abstract contract for all defenses.
    The pipeline only ever calls defense.run().
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @abstractmethod
    def run(
        self,
        classifier: PyTorchClassifier,
        x_train: "np.ndarray",
        y_train: "np.ndarray",
        nb_epochs: int,
    ) -> DefenseResult:
        """
        Apply defense to the classifier.
        Returns a DefenseResult with the hardened classifier.
        """
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique string identifier e.g. 'adversarial_training'"""
        ...
