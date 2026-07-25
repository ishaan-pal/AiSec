from abc import ABC, abstractmethod
from typing import Any
import torch
from torch.utils.data import DataLoader
from backend.core.config import Settings


class BaseAdapter(ABC):
    """
    Abstract contract for all modality adapters.
    The pipeline never cares if input is image/text/audio.
    It only calls these methods.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.device = torch.device(settings.device.resolve())

    @abstractmethod
    def load_model(self) -> torch.nn.Module:
        """
        Load and return the model, moved to correct device.
        Must NOT be hardcoded to any architecture.
        Architecture is resolved from settings.model.name
        """
        ...

    @abstractmethod
    def load_dataset(self) -> tuple[DataLoader, DataLoader]:
        """
        Return (train_loader, test_loader).
        Must NOT be hardcoded to any dataset.
        Dataset is resolved from settings.dataset.name
        """
        ...

    @abstractmethod
    def preprocess(self, x: Any) -> torch.Tensor:
        """
        Apply modality-specific preprocessing.
        Returns a normalized tensor ready for inference.
        """
        ...

    @abstractmethod
    def get_input_shape(self) -> tuple[int, ...]:
        """
        Return model's expected input shape as (C, H, W) for images,
        (seq_len, features) for text, etc.
        """
        ...

    @abstractmethod
    def get_num_classes(self) -> int:
        """Return number of output classes."""
        ...

    @abstractmethod
    def get_normalization(self) -> tuple[list[float], list[float]]:
        """
        Return (mean, std) used for input normalization.
        Required by ART to compute perturbations in the correct space.
        """
        ...
