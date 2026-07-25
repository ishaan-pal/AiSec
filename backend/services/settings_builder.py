"""Merge overrides into Settings for API and Celery jobs."""

from backend.core.config import Settings, get_settings, materialize_settings


def build_settings(
    *,
    model_name: str | None = None,
    dataset_name: str | None = None,
    attack_names: list[str] | None = None,
    model_overrides: dict | None = None,
    dataset_overrides: dict | None = None,
) -> Settings:
    base = get_settings()
    model = {**base.model.model_dump(), **(model_overrides or {})}
    dataset = {**base.dataset.model_dump(), **(dataset_overrides or {})}
    attack = base.attack.model_dump()

    if model_name:
        model["name"] = model_name
    if dataset_name:
        dataset["name"] = dataset_name
    if attack_names:
        attack = {**attack, "enabled": attack_names}

    return materialize_settings(Settings(
        platform=base.platform.model_dump(),
        pipeline=base.pipeline.model_dump(),
        model=model,
        dataset=dataset,
        attack=attack,
        paths=base.paths.model_dump(),
        device=base.device.model_dump(),
    ))
