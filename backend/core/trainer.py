import torch
import torch.nn as nn
import numpy as np
from torch.optim import SGD
from torch.optim.lr_scheduler import CosineAnnealingWarmRestarts
from torchvision import transforms
from torch.utils.data import DataLoader
from pathlib import Path
from backend.core.config import get_settings, Settings
from backend.loaders.pytorch_model_loader import PyTorchModelLoader
from backend.loaders.torchvision_dataset_loader import (
    DATASET_NORMALIZATION,
    TORCHVISION_DATASET_REGISTRY,
)


class Cutout:
    """
    Randomly masks a square patch during training.
    Paper: DeVries & Taylor, "Improved Regularization with Cutout" (2017)
    """
    def __init__(self, n_holes: int = 1, length: int = 16) -> None:
        self.n_holes = n_holes
        self.length  = length

    def __call__(self, img: torch.Tensor) -> torch.Tensor:
        h, w = img.shape[1], img.shape[2]
        mask = torch.ones(h, w, dtype=torch.float32)
        for _ in range(self.n_holes):
            cx = np.random.randint(w)
            cy = np.random.randint(h)
            x1 = max(0, cx - self.length // 2)
            x2 = min(w, cx + self.length // 2)
            y1 = max(0, cy - self.length // 2)
            y2 = min(h, cy + self.length // 2)
            mask[y1:y2, x1:x2] = 0.0
        return img * mask


def _get_train_transform(
    modality: str,
    mean: list[float],
    std: list[float],
    input_shape: list[int],
) -> transforms.Compose:
    if modality == "image":
        h       = input_shape[1] if len(input_shape) == 3 else 32
        padding = max(1, h // 8)
        return transforms.Compose([
            transforms.RandomCrop(h, padding=padding),
            transforms.RandomHorizontalFlip(),
            transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2),
            transforms.ToTensor(),
            transforms.Normalize(mean=mean, std=std),
            Cutout(n_holes=1, length=h // 2),
        ])
    elif modality == "text":
        raise NotImplementedError("Text augmentation not yet implemented.")
    elif modality == "audio":
        raise NotImplementedError("Audio augmentation not yet implemented.")
    else:
        raise ValueError(f"Unknown modality '{modality}'.")


def _get_test_transform(mean: list[float], std: list[float]) -> transforms.Compose:
    return transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize(mean=mean, std=std),
    ])


def _build_loaders(
    settings: Settings,
    mean: list[float],
    std: list[float],
    modality: str,
) -> tuple[DataLoader, DataLoader]:
    dataset_name = settings.dataset.name
    if dataset_name not in TORCHVISION_DATASET_REGISTRY:
        raise ValueError(
            f"Dataset '{dataset_name}' not in registry. "
            f"Available: {list(TORCHVISION_DATASET_REGISTRY.keys())}"
        )
    dataset_fn = TORCHVISION_DATASET_REGISTRY[dataset_name]
    root       = str(settings.dataset.root)

    train_dataset = dataset_fn(
        root=root, train=True, download=settings.dataset.download,
        transform=_get_train_transform(modality, mean, std, settings.model.input_shape),
    )
    test_dataset = dataset_fn(
        root=root, train=False, download=settings.dataset.download,
        transform=_get_test_transform(mean, std),
    )

    num_workers = settings.dataset.num_workers
    try:
        with open("/proc/version") as f:
            if "microsoft" in f.read().lower():
                num_workers = 0
    except FileNotFoundError:
        pass

    train_loader = DataLoader(
        train_dataset, batch_size=settings.dataset.batch_size,
        shuffle=True, num_workers=num_workers,
        pin_memory=torch.cuda.is_available(),
    )
    test_loader = DataLoader(
        test_dataset, batch_size=settings.dataset.batch_size,
        shuffle=False, num_workers=num_workers,
        pin_memory=torch.cuda.is_available(),
    )
    return train_loader, test_loader


def _infer_modality(dataset_name: str) -> str:
    image_datasets = {"cifar10", "cifar100", "imagenet", "mnist"}
    text_datasets  = {"imdb", "sst2", "agnews"}
    audio_datasets = {"speechcommands", "audiomnist"}
    if dataset_name in image_datasets:
        return "image"
    elif dataset_name in text_datasets:
        return "text"
    elif dataset_name in audio_datasets:
        return "audio"
    else:
        raise ValueError(
            f"Cannot infer modality for '{dataset_name}'. "
            f"Add modality field to config.yaml."
        )


def train() -> Path:
    settings     = get_settings()
    device       = torch.device(settings.device.resolve())
    save_dir     = settings.paths.trained_models
    save_dir.mkdir(parents=True, exist_ok=True)
    save_path    = save_dir / f"{settings.model.name}_{settings.dataset.name}.pth"
    dataset_name = settings.dataset.name
    modality     = _infer_modality(dataset_name)

    if dataset_name not in DATASET_NORMALIZATION:
        raise ValueError(f"No normalization stats for '{dataset_name}'.")
    mean, std = DATASET_NORMALIZATION[dataset_name]

    print(f"{'═'*56}")
    print(f"  AI Security Platform — Model Trainer")
    print(f"{'═'*56}")
    print(f"  Model        : {settings.model.name}")
    print(f"  Dataset      : {dataset_name}")
    print(f"  Modality     : {modality}")
    print(f"  Device       : {device}")
    print(f"  Scheduler    : CosineAnnealingWarmRestarts (T0=50)")
    print(f"  Augmentation : {modality}-specific pipeline")
    print(f"  Save to      : {save_path}")
    print(f"{'═'*56}\n")

    train_settings = Settings(
        model={
            "name":        settings.model.name,
            "framework":   settings.model.framework,
            "num_classes": settings.model.num_classes,
            "input_shape": settings.model.input_shape,
            "weights":     "NONE",
            "checkpoint":  None,
        },
        dataset=settings.dataset.model_dump(),
        attack=settings.attack.model_dump(),
        paths=settings.paths.model_dump(),
        device=settings.device.model_dump(),
    )

    model                     = PyTorchModelLoader(train_settings).load()
    train_loader, test_loader = _build_loaders(train_settings, mean, std, modality)

    optimizer = SGD(
        model.parameters(),
        lr=0.1,
        momentum=0.9,
        weight_decay=5e-4,
        nesterov=True,
    )
    criterion = nn.CrossEntropyLoss()

    # Warm restarts: LR resets every T0 epochs
    # Gives the model two fresh bursts of high LR to escape local minima
    # Epoch 1-50: first cosine cycle
    # Epoch 51-100: second cosine cycle (LR resets to 0.1 at epoch 51)
    epochs    = 100
    scheduler = CosineAnnealingWarmRestarts(optimizer, T_0=50, T_mult=1, eta_min=1e-4)
    best_acc  = 0.0

    for epoch in range(1, epochs + 1):
        model.train()
        train_loss = correct = total = 0

        for x, y in train_loader:
            x, y = x.to(device), y.to(device)
            optimizer.zero_grad()
            logits = model(x)
            loss   = criterion(logits, y)
            loss.backward()
            optimizer.step()
            train_loss += loss.item() * len(x)
            correct    += logits.argmax(1).eq(y).sum().item()
            total      += len(x)

        train_acc  = correct / total
        train_loss = train_loss / total
        scheduler.step()

        if epoch % 10 == 0 or epoch == 1:
            model.eval()
            val_correct = val_total = 0
            with torch.no_grad():
                for x, y in test_loader:
                    x, y = x.to(device), y.to(device)
                    val_correct += model(x).argmax(1).eq(y).sum().item()
                    val_total   += len(x)
            val_acc = val_correct / val_total

            if val_acc > best_acc:
                best_acc = val_acc
                torch.save(model.state_dict(), save_path)
                tag = " ← best"
            else:
                tag = ""

            print(
                f"  Epoch {epoch:>3}/{epochs} | "
                f"loss={train_loss:.4f} | "
                f"train={train_acc:.2%} | "
                f"val={val_acc:.2%}{tag}"
            )
        else:
            print(
                f"  Epoch {epoch:>3}/{epochs} | "
                f"loss={train_loss:.4f} | "
                f"train={train_acc:.2%}"
            )

    print(f"\n{'═'*56}")
    print(f"  Training complete")
    print(f"  Best val accuracy : {best_acc:.2%}")
    print(f"  Checkpoint saved  : {save_path}")
    print(f"{'═'*56}")
    return save_path


if __name__ == "__main__":
    train()
