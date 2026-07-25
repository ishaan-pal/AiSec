"""Build Settings from uploaded model/dataset/config IDs."""

from backend.core.config import Settings, get_settings, materialize_settings, resolve_data_path
from backend.services.upload_service import UploadService


def build_settings_from_uploads(
    model_id: str | None,
    dataset_id: str | None,
    config_id: str | None,
    attack_names: list[str] | None = None,
) -> Settings:
    svc = UploadService()
    base = get_settings()

    model_overrides: dict = {}
    dataset_overrides: dict = {}

    if config_id:
        cfg = svc.get_config(config_id)
        model_overrides = {
            **base.model.model_dump(),
            "num_classes": cfg["num_classes"],
            "input_shape": cfg["input_shape"],
            "framework": cfg.get("framework", base.model.framework),
            "task": cfg.get("task", base.model.task),
            "modality": _task_to_modality(cfg.get("task", base.model.task)),
            "weights": "NONE",
            "checkpoint": None,
        }
        if cfg.get("normalization_mean") and cfg.get("normalization_std"):
            dataset_overrides["normalization_mean"] = cfg["normalization_mean"]
            dataset_overrides["normalization_std"] = cfg["normalization_std"]

    if model_id:
        path = svc.get_model_path(model_id)
        model_overrides = {
            **(model_overrides or base.model.model_dump()),
            "checkpoint": str(resolve_data_path(path)),
            "weights": "NONE",
        }

    if dataset_id:
        path = svc.get_dataset_path(dataset_id)
        dataset_overrides = {
            **base.dataset.model_dump(),
            **dataset_overrides,
            "root": str(resolve_data_path(path)),
            "name": "custom",
            "loader_key": "imagefolder",
            "download": False,
        }

    attack_overrides: dict = {}
    if attack_names:
        attack_overrides = {**base.attack.model_dump(), "enabled": attack_names}

    raw = Settings(
        platform=base.platform.model_dump(),
        pipeline=base.pipeline.model_dump(),
        model=model_overrides or base.model.model_dump(),
        dataset=dataset_overrides or base.dataset.model_dump(),
        attack=attack_overrides or base.attack.model_dump(),
        paths=base.paths.model_dump(),
        device=base.device.model_dump(),
    )
    return materialize_settings(raw)


def _task_to_modality(task: str) -> str:
    if task.startswith("text"):
        return "text"
    if task.startswith("audio"):
        return "audio"
    return "image"
