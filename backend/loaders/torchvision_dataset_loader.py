import torch
from torch.utils.data import DataLoader
from torchvision import datasets, transforms
from backend.core.config import Settings
from backend.core.registry import loader_registry
from backend.loaders.base import BaseDatasetLoader


# Normalization stats per dataset.
# Add new datasets here — nothing else changes.
DATASET_NORMALIZATION: dict[str, tuple[list[float], list[float]]] = {
    "cifar10":   ([0.4914, 0.4822, 0.4465], [0.2470, 0.2435, 0.2616]),
    "cifar100":  ([0.5071, 0.4867, 0.4408], [0.2675, 0.2565, 0.2761]),
    "imagenet":  ([0.485,  0.456,  0.406 ], [0.229,  0.224,  0.225 ]),
    "mnist":     ([0.1307],                  [0.3081]),
}

# torchvision dataset constructors.
# Add new datasets here — nothing else changes.
TORCHVISION_DATASET_REGISTRY: dict[str, callable] = {
    "cifar10":  datasets.CIFAR10,
    "cifar100": datasets.CIFAR100,
    "mnist":    datasets.MNIST,
}


@loader_registry.register("torchvision")
class TorchvisionDatasetLoader(BaseDatasetLoader):
    """
    Loads torchvision datasets by name from settings.
    Returns (train_loader, test_loader).
    Normalization stats are resolved automatically per dataset.
    """

    def __init__(self, settings: Settings) -> None:
        super().__init__(settings)

    def load(self) -> tuple[DataLoader, DataLoader]:
        dataset_name = self.settings.dataset.name

        if dataset_name not in TORCHVISION_DATASET_REGISTRY:
            raise ValueError(
                f"Dataset '{dataset_name}' not in registry. "
                f"Available: {list(TORCHVISION_DATASET_REGISTRY.keys())}"
            )

        if dataset_name not in DATASET_NORMALIZATION:
            raise ValueError(
                f"No normalization stats for '{dataset_name}'. "
                f"Add them to DATASET_NORMALIZATION."
            )

        mean, std = DATASET_NORMALIZATION[dataset_name]
        dataset_fn = TORCHVISION_DATASET_REGISTRY[dataset_name]
        root = str(self.settings.dataset.root)

        transform = transforms.Compose([
            transforms.ToTensor(),
            transforms.Normalize(mean=mean, std=std),
        ])

        train_dataset = dataset_fn(
            root=root,
            train=True,
            download=self.settings.dataset.download,
            transform=transform,
        )
        test_dataset = dataset_fn(
            root=root,
            train=False,
            download=self.settings.dataset.download,
            transform=transform,
        )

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

        print(f"[DatasetLoader] Loaded '{dataset_name}'")
        print(f"  Train samples : {len(train_dataset)}")
        print(f"  Test samples  : {len(test_dataset)}")
        print(f"  Batch size    : {self.settings.dataset.batch_size}")
        print(f"  Normalization : mean={mean} std={std}")

        return train_loader, test_loader

    def get_normalization(self, dataset_name: str) -> tuple[list[float], list[float]]:
        if dataset_name not in DATASET_NORMALIZATION:
            raise ValueError(f"No normalization stats for '{dataset_name}'.")
        return DATASET_NORMALIZATION[dataset_name]
