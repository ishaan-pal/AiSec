import numpy as np
from art.defences.trainer import AdversarialTrainer as ARTAdversarialTrainer
from art.attacks.evasion import ProjectedGradientDescent
from art.estimators.classification import PyTorchClassifier
from backend.core.config import Settings
from backend.core.registry import defense_registry
from backend.attacks.base_defense import BaseDefense, DefenseResult
from backend.core.logging_config import get_logger

logger = get_logger(__name__)


@defense_registry.register("adversarial_training")
class AdversarialTrainingDefense(BaseDefense):
    """
    Adversarial training defense using ART's AdversarialTrainer.
    Retrains the model on a mix of clean + adversarial examples.

    Paper: Madry et al., "Towards Deep Learning Models Resistant
           to Adversarial Attacks" (2017)

    ART handles all math. We only configure and orchestrate.
    """

    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)

    @property
    def name(self) -> str:
        return "adversarial_training"

    def run(
        self,
        classifier: PyTorchClassifier,
        x_train: np.ndarray,
        y_train: np.ndarray,
        nb_epochs: int = 10,
    ) -> DefenseResult:
        logger.info(
            f"[AdversarialTraining] Starting | "
            f"samples={len(x_train)} | epochs={nb_epochs}"
        )

        # PGD is the standard attack for adversarial training
        # Using config values — not hardcoded
        pgd = ProjectedGradientDescent(
            estimator=classifier,
            eps=self.settings.attack.pgd_epsilon,
            eps_step=self.settings.attack.pgd_step_size,
            max_iter=self.settings.attack.pgd_max_iter,
            batch_size=self.settings.attack.art_batch_size,
        )

        trainer = ARTAdversarialTrainer(
            classifier=classifier,
            attacks=pgd,
            ratio=0.5,   # 50% clean + 50% adversarial each batch
        )

        trainer.fit(
            x=x_train,
            y=y_train,
            nb_epochs=nb_epochs,
            batch_size=self.settings.attack.art_batch_size,
        )

        logger.info(f"[AdversarialTraining] Complete")

        return DefenseResult(
            defense_name=self.name,
            epochs_trained=nb_epochs,
            hardened_classifier=classifier,
        )
