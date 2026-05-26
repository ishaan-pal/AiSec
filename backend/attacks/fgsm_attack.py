import numpy as np
from art.attacks.evasion import FastGradientMethod
from art.estimators.classification import PyTorchClassifier
from backend.core.config import Settings
from backend.core.registry import attack_registry
from backend.attacks.base import BaseAttack, AttackResult


@attack_registry.register("fgsm")
class FGSMAttack(BaseAttack):
    """
    Fast Gradient Sign Method — single-step attack.
    Paper: Goodfellow et al., 2014
    """

    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)
        self._epsilon = settings.attack.fgsm_epsilon

    @property
    def name(self) -> str:
        return "fgsm"

    @property
    def epsilon(self) -> float:
        return self._epsilon

    def run(
        self,
        classifier: PyTorchClassifier,
        x: np.ndarray,
        y: np.ndarray,
    ) -> AttackResult:
        print(f"[FGSM] Running attack | epsilon={self._epsilon} | samples={len(x)}")

        attack = FastGradientMethod(
            estimator=classifier,
            eps=self._epsilon,
            eps_step=self._epsilon,
            batch_size=self.settings.attack.art_batch_size,
        )

        x_adv       = attack.generate(x=x)
        clean_preds = np.argmax(classifier.predict(x), axis=1)
        adv_preds   = np.argmax(classifier.predict(x_adv), axis=1)

        print(f"[FGSM] Done")

        return AttackResult(
            attack_name=self.name,
            epsilon=self._epsilon,
            adversarial_examples=x_adv,
            original_examples=x,
            original_labels=y,
            adversarial_predictions=adv_preds,
            clean_predictions=clean_preds,
        )
