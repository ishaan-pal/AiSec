from abc import ABC, abstractmethod
from pathlib import Path
import torch.nn as nn
from torch.utils.data import DataLoader
from backend.core.config import Settings


class BaseModelLoader(ABC):
    """
    Abstract contract for loading models.
    Supports multiple frameworks via subclasses.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @abstractmethod
    def load(self, path: Path | None = None) -> nn.Module:
        """
        Load a model by name from settings or from an explicit path.
        Returns an nn.Module moved to the correct device.
        """
        ...


class BaseDatasetLoader(ABC):
    """
    Abstract contract for loading datasets.
    Returns standard DataLoaders regardless of dataset source.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @abstractmethod
    def load(self) -> tuple[DataLoader, DataLoader]:
        """
        Return (train_loader, test_loader).
        Source (torchvision / HuggingFace / custom) is an implementation detail.
        """
        ...
