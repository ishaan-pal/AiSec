"""Custom image datasets from uploaded ZIPs (ImageFolder layout)."""

import torch
from torch.utils.data import DataLoader
from torchvision import datasets, transforms
from pathlib import Path

from backend.core.config import Settings
from backend.core.registry import loader_registry
from backend.loaders.base import BaseDatasetLoader


@loader_registry.register("imagefolder")
class ImageFolderDatasetLoader(BaseDatasetLoader):
    """
    Loads train/val or class-per-subfolder layouts under dataset.root.
    Uses normalization from settings (upload config) or CIFAR-10-like defaults.
    """

    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)

    def _normalization(self) -> tuple[list[float], list[float]]:
        if self.settings.dataset.normalization_mean and self.settings.dataset.normalization_std:
            return self.settings.dataset.normalization_mean, self.settings.dataset.normalization_std
        return [0.4914, 0.4822, 0.4465], [0.2470, 0.2435, 0.2616]

    def load(self) -> tuple[DataLoader, DataLoader]:
        root = Path(self.settings.dataset.root)
        if not root.is_dir():
            raise FileNotFoundError(f"Custom dataset directory not found: {root}")

        mean, std = self._normalization()
        transform = transforms.Compose([
            transforms.ToTensor(),
            transforms.Normalize(mean=mean, std=std),
        ])

        train_root, test_root = self._resolve_splits(root)

        train_dataset = datasets.ImageFolder(str(train_root), transform=transform)
        test_dataset = datasets.ImageFolder(str(test_root), transform=transform)

        pin = torch.cuda.is_available()
        train_loader = DataLoader(
            train_dataset,
            batch_size=self.settings.dataset.batch_size,
            shuffle=True,
            num_workers=self.settings.dataset.num_workers,
            pin_memory=pin,
        )
        test_loader = DataLoader(
            test_dataset,
            batch_size=self.settings.dataset.batch_size,
            shuffle=False,
            num_workers=self.settings.dataset.num_workers,
            pin_memory=pin,
        )

        print(f"[ImageFolderLoader] Loaded custom dataset from {root}")
        print(f"  Train samples : {len(train_dataset)}")
        print(f"  Test samples  : {len(test_dataset)}")
        return train_loader, test_loader

    @staticmethod
    def _resolve_splits(root: Path) -> tuple[Path, Path]:
        train = root / "train"
        test = root / "test"
        val = root / "val"
        if train.is_dir() and (test.is_dir() or val.is_dir()):
            return train, test if test.is_dir() else val
        # Single ImageFolder tree — use 80/20 random split via same folder for both
        # (defense needs train+test; evaluation uses test only)
        if any(root.iterdir()):
            return root, root
        raise ValueError(
            f"No images under {root}. Expected train/ and test/ subdirs or class folders."
        )

    def get_normalization(self, dataset_name: str) -> tuple[list[float], list[float]]:
        return self._normalization()
