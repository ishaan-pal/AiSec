import torch
import numpy as np
from torch.utils.data import DataLoader
from art.estimators.classification import PyTorchClassifier
from backend.core.config import Settings
from backend.core.registry import adapter_registry, loader_registry
from backend.adapters.base import BaseAdapter
from backend.loaders.torchvision_dataset_loader import DATASET_NORMALIZATION
import torch.nn as nn


@adapter_registry.register("image")
class ImageAdapter(BaseAdapter):
    """
    Modality adapter for image classification.

    Normalization contract:
    - DataLoader applies normalization via torchvision transforms
    - Data arrives at ART already normalized
    - ART preprocessing must be (0, 1) — identity — to avoid double normalization
    - ART still needs mean/std exposed for external use (e.g. attack visualizations)
    """

    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)
        self._model: nn.Module | None = None
        self._art_classifier: PyTorchClassifier | None = None

    def load_model(self) -> nn.Module:
        framework  = self.settings.model.framework
        loader_cls = loader_registry.get(framework)
        loader     = loader_cls(self.settings)
        self._model = loader.load()
        return self._model

    def load_dataset(self) -> tuple[DataLoader, DataLoader]:
        loader_cls = loader_registry.get("torchvision")
        loader     = loader_cls(self.settings)
        return loader.load()

    def preprocess(self, x: np.ndarray | torch.Tensor) -> torch.Tensor:
        if isinstance(x, np.ndarray):
            x = torch.from_numpy(x).float()
        return x.to(self.device)

    def get_input_shape(self) -> tuple[int, ...]:
        return tuple(self.settings.model.input_shape)

    def get_num_classes(self) -> int:
        return self.settings.model.num_classes

    def get_normalization(self) -> tuple[list[float], list[float]]:
        dataset_name = self.settings.dataset.name
        if dataset_name not in DATASET_NORMALIZATION:
            raise ValueError(f"No normalization stats for '{dataset_name}'.")
        return DATASET_NORMALIZATION[dataset_name]

    def get_art_classifier(self) -> PyTorchClassifier:
        if self._art_classifier is not None:
            return self._art_classifier

        if self._model is None:
            self.load_model()

        input_shape = self.get_input_shape()
        nb_classes  = self.get_num_classes()
        mean, std   = self.get_normalization()

        # Data is pre-normalized by DataLoader transforms.
        # ART preprocessing=(mean, std) would normalize AGAIN — incorrect.
        # Pass identity preprocessing: mean=0, std=1 per channel.
        channels = input_shape[0]
        identity_mean = [0.0] * channels
        identity_std  = [1.0] * channels

        self._art_classifier = PyTorchClassifier(
            model=self._model,
            loss=torch.nn.CrossEntropyLoss(),
            optimizer=torch.optim.Adam(self._model.parameters(), lr=0.001),
            input_shape=input_shape,
            nb_classes=nb_classes,
            preprocessing=(identity_mean, identity_std),
            device_type=self.settings.device.resolve(),
        )

        print(f"[ImageAdapter] ART classifier ready")
        print(f"  Input shape    : {input_shape}")
        print(f"  Classes        : {nb_classes}")
        print(f"  Data norm      : mean={mean} std={std}  (applied by DataLoader)")
        print(f"  ART preprocess : identity (data already normalized)")

        return self._art_classifier
