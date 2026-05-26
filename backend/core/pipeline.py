"""
Resolve pipeline components from settings via registries.
Keeps services framework- and modality-agnostic.
"""

from backend.core.config import Settings
from backend.core.constants import DATASET_LOADER_OVERRIDES, MODALITY_DEFAULTS
from backend.core.registry import (
    adapter_registry,
    attack_registry,
    defense_registry,
    evaluator_registry,
    loader_registry,
)


def _modality_defaults(settings: Settings) -> dict[str, str]:
    modality = settings.model.modality
    if modality not in MODALITY_DEFAULTS:
        raise ValueError(
            f"Modality '{modality}' is not configured. "
            f"Supported: {list(MODALITY_DEFAULTS.keys())}"
        )
    return MODALITY_DEFAULTS[modality]


def resolve_model_loader_key(settings: Settings) -> str:
    return settings.model.framework


def resolve_dataset_loader_key(settings: Settings) -> str:
    if settings.dataset.loader_key:
        return settings.dataset.loader_key
    if settings.dataset.name in DATASET_LOADER_OVERRIDES:
        return DATASET_LOADER_OVERRIDES[settings.dataset.name]
    defaults = _modality_defaults(settings)
    return defaults["dataset_loader"]


def resolve_adapter_key(settings: Settings) -> str:
    return settings.model.adapter_key or _modality_defaults(settings)["adapter"]


def resolve_evaluator_key(settings: Settings) -> str:
    return settings.pipeline.evaluator_key or _modality_defaults(settings)["evaluator"]


def resolve_defense_key(settings: Settings, defense_name: str | None = None) -> str:
    return defense_name or settings.pipeline.defense_key


def create_model_loader(settings: Settings):
    key = resolve_model_loader_key(settings)
    return loader_registry.get(key)(settings)


def create_dataset_loader(settings: Settings):
    key = resolve_dataset_loader_key(settings)
    return loader_registry.get(key)(settings)


def create_adapter(settings: Settings):
    key = resolve_adapter_key(settings)
    return adapter_registry.get(key)(settings)


def create_evaluator(settings: Settings):
    return evaluator_registry.get(resolve_evaluator_key(settings))()


def create_attack(settings: Settings, attack_name: str):
    return attack_registry.get(attack_name)(settings)


def create_defense(settings: Settings, defense_name: str | None = None):
    key = resolve_defense_key(settings, defense_name)
    return defense_registry.get(key)(settings)
