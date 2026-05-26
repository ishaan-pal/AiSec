"""
Import once at process startup to register all loaders, adapters, attacks, defenses, evaluators.
Add new plugins here when extending frameworks or modalities.
"""


def register_all_plugins() -> None:
    import backend.loaders.pytorch_model_loader  # noqa: F401
    import backend.loaders.torchvision_dataset_loader  # noqa: F401
    import backend.loaders.imagefolder_dataset_loader  # noqa: F401
    import backend.adapters.image_adapter  # noqa: F401
    import backend.attacks.fgsm_attack  # noqa: F401
    import backend.attacks.pgd_attack  # noqa: F401
    import backend.attacks.adversarial_training  # noqa: F401
    import backend.evaluators.robustness_evaluator  # noqa: F401


register_all_plugins()
