import torch
import torch.nn as nn
from pathlib import Path
from torchvision import models
from backend.core.config import Settings
from backend.core.registry import loader_registry
from backend.loaders.base import BaseModelLoader

TORCHVISION_MODEL_REGISTRY: dict[str, callable] = {
    "resnet18":        models.resnet18,
    "resnet34":        models.resnet34,
    "resnet50":        models.resnet50,
    "mobilenet_v2":    models.mobilenet_v2,
    "mobilenet_v3":    models.mobilenet_v3_small,
    "efficientnet_b0": models.efficientnet_b0,
}


@loader_registry.register("pytorch")
class PyTorchModelLoader(BaseModelLoader):

    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)
        self.device = torch.device(settings.device.resolve())

    def load(self, path: Path | None = None) -> nn.Module:
        model_name   = self.settings.model.name
        num_classes  = self.settings.model.num_classes
        weights_cfg  = self.settings.model.weights
        # Explicit path arg > config checkpoint > nothing
        checkpoint   = path or self.settings.model.checkpoint

        if model_name not in TORCHVISION_MODEL_REGISTRY:
            raise ValueError(
                f"Model '{model_name}' not in registry. "
                f"Available: {list(TORCHVISION_MODEL_REGISTRY.keys())}"
            )

        model_fn = TORCHVISION_MODEL_REGISTRY[model_name]
        model    = model_fn(weights="DEFAULT" if weights_cfg == "DEFAULT" else None)
        model    = self._adapt_classifier_head(model, model_name, num_classes)

        if checkpoint is not None and Path(checkpoint).exists():
            state = torch.load(checkpoint, map_location=self.device)
            model.load_state_dict(state)
            print(f"[ModelLoader] Loaded checkpoint → {checkpoint}")
        elif checkpoint is not None:
            print(f"[ModelLoader] WARNING: checkpoint not found at {checkpoint}, using random weights")

        model = model.to(self.device)
        model.eval()
        print(f"[ModelLoader] '{model_name}' → {num_classes} classes → {self.device}")
        return model

    def _adapt_classifier_head(
        self, model: nn.Module, model_name: str, num_classes: int
    ) -> nn.Module:
        if model_name.startswith("resnet"):
            model.fc = nn.Linear(model.fc.in_features, num_classes)
        elif model_name.startswith("mobilenet"):
            model.classifier[-1] = nn.Linear(model.classifier[-1].in_features, num_classes)
        elif model_name.startswith("efficientnet"):
            model.classifier[-1] = nn.Linear(model.classifier[-1].in_features, num_classes)
        else:
            raise NotImplementedError(f"Head adaptation not implemented for '{model_name}'")
        return model
