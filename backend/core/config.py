import os
from pydantic_settings import BaseSettings, YamlConfigSettingsSource, PydanticBaseSettingsSource
from pydantic import Field
from pathlib import Path
from typing import Tuple, Type

_CONFIG_PATH = Path(__file__).resolve().parent.parent.parent / "config.yaml"


class PlatformConfig(BaseSettings):
    model_config = {"frozen": True}
    name: str = Field(default="AI Security Platform")
    version: str = Field(default="0.1.0")
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )


class PipelineConfig(BaseSettings):
    """Registry keys for orchestration — swap when adding frameworks/modalities."""
    model_config = {"frozen": True}
    evaluator_key: str = Field(default="robustness")
    defense_key: str = Field(default="adversarial_training")
    celery_queue: str = Field(default="gpu")


class ModelConfig(BaseSettings):
    model_config = {"frozen": True}
    name: str = Field(default="resnet18")
    framework: str = Field(default="pytorch")
    task: str = Field(default="image_classification")
    modality: str = Field(default="image")
    adapter_key: str | None = Field(default=None, description="Override adapter registry key")
    num_classes: int = Field(default=10)
    input_shape: list[int] = Field(default=[3, 32, 32])
    weights: str = Field(default="NONE")
    checkpoint: Path | None = Field(default=None)


class DatasetConfig(BaseSettings):
    model_config = {"frozen": True}
    name: str = Field(default="cifar10")
    loader_key: str | None = Field(default=None, description="Override dataset loader registry key")
    root: Path = Field(default=Path("datasets"))
    batch_size: int = Field(default=64)
    num_workers: int = Field(default=0)
    download: bool = Field(default=True)
    normalization_mean: list[float] | None = Field(default=None)
    normalization_std: list[float] | None = Field(default=None)


class AttackConfig(BaseSettings):
    model_config = {"frozen": True}
    enabled: list[str] = Field(default=["fgsm", "pgd"])
    fgsm_epsilon: float = Field(default=0.03)
    pgd_epsilon: float = Field(default=0.03)
    pgd_step_size: float = Field(default=0.007)
    pgd_max_iter: int = Field(default=40)
    pgd_num_random_init: int = Field(default=1)
    art_batch_size: int = Field(default=32)


class PathsConfig(BaseSettings):
    model_config = {"frozen": True}
    uploads: Path = Field(default=Path("uploads"))
    datasets: Path = Field(default=Path("datasets"))
    generated_attacks: Path = Field(default=Path("generated_attacks"))
    trained_models: Path = Field(default=Path("trained_models"))
    reports: Path = Field(default=Path("reports"))


class DeviceConfig(BaseSettings):
    model_config = {"frozen": True}
    device: str = Field(default="auto")

    def resolve(self) -> str:
        import torch
        if self.device == "auto":
            return "cuda" if torch.cuda.is_available() else "cpu"
        return self.device


class Settings(BaseSettings):
    model_config = {
        "frozen": True,
        "yaml_file": _CONFIG_PATH,
        "env_nested_delimiter": "__",
        "env_prefix": "AISEC_",
    }
    platform: PlatformConfig = Field(default_factory=PlatformConfig)
    pipeline: PipelineConfig = Field(default_factory=PipelineConfig)
    model: ModelConfig = Field(default_factory=ModelConfig)
    dataset: DatasetConfig = Field(default_factory=DatasetConfig)
    attack: AttackConfig = Field(default_factory=AttackConfig)
    paths: PathsConfig = Field(default_factory=PathsConfig)
    device: DeviceConfig = Field(default_factory=DeviceConfig)

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: Type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> Tuple[PydanticBaseSettingsSource, ...]:
        return (init_settings, env_settings, YamlConfigSettingsSource(settings_cls))


_settings: Settings | None = None


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent.parent


def resolve_data_path(path: Path | str) -> Path:
    p = Path(path)
    return p if p.is_absolute() else project_root() / p


def materialize_settings(raw: Settings) -> Settings:
    """Resolve relative paths to absolute project paths for workers and API."""
    paths = {k: resolve_data_path(v) for k, v in raw.paths.model_dump().items()}
    dataset = raw.dataset.model_dump()
    dataset["root"] = resolve_data_path(dataset["root"])
    model = raw.model.model_dump()
    if model.get("checkpoint"):
        model["checkpoint"] = resolve_data_path(model["checkpoint"])
    return Settings(
        platform=raw.platform.model_dump(),
        pipeline=raw.pipeline.model_dump(),
        model=model,
        dataset=dataset,
        attack=raw.attack.model_dump(),
        paths=paths,
        device=raw.device.model_dump(),
    )


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = materialize_settings(Settings())
    return _settings


def reset_settings() -> None:
    global _settings
    _settings = None


def get_cors_origins() -> list[str]:
    env = os.getenv("AISEC_CORS_ORIGINS", "")
    if env.strip():
        return [o.strip() for o in env.split(",") if o.strip()]
    return list(get_settings().platform.cors_origins)
