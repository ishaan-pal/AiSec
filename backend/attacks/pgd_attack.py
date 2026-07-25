import numpy as np
from art.attacks.evasion import ProjectedGradientDescent
from art.estimators.classification import PyTorchClassifier
from backend.core.config import Settings
from backend.core.registry import attack_registry
from backend.attacks.base import BaseAttack, AttackResult


@attack_registry.register("pgd")
class PGDAttack(BaseAttack):
    """
    Projected Gradient Descent — iterative attack, stronger than FGSM.
    Paper: Madry et al., 2017
    """

    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)
        self._epsilon         = settings.attack.pgd_epsilon
        self._step_size       = settings.attack.pgd_step_size
        self._max_iter        = settings.attack.pgd_max_iter
        self._num_random_init = settings.attack.pgd_num_random_init

    @property
    def name(self) -> str:
        return "pgd"

    @property
    def epsilon(self) -> float:
        return self._epsilon

    def run(
        self,
        classifier: PyTorchClassifier,
        x: np.ndarray,
        y: np.ndarray,
    ) -> AttackResult:
        print(
            f"[PGD] Running attack | epsilon={self._epsilon} "
            f"| step={self._step_size} | iters={self._max_iter} "
            f"| samples={len(x)}"
        )

        attack = ProjectedGradientDescent(
            estimator=classifier,
            eps=self._epsilon,
            eps_step=self._step_size,
            max_iter=self._max_iter,
            num_random_init=self._num_random_init,
            batch_size=self.settings.attack.art_batch_size,
        )

        x_adv       = attack.generate(x=x)
        clean_preds = np.argmax(classifier.predict(x), axis=1)
        adv_preds   = np.argmax(classifier.predict(x_adv), axis=1)

        print(f"[PGD] Done")

        return AttackResult(
            attack_name=self.name,
            epsilon=self._epsilon,
            adversarial_examples=x_adv,
            original_examples=x,
            original_labels=y,
            adversarial_predictions=adv_preds,
            clean_predictions=clean_preds,
        )
