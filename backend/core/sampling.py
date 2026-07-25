"""Shared batch collection for evaluation and defense pipelines."""

import numpy as np


def collect_samples(loader, num_samples: int) -> tuple[np.ndarray, np.ndarray]:
    x_list: list[np.ndarray] = []
    y_list: list[np.ndarray] = []
    collected = 0
    for x_batch, y_batch in loader:
        x_list.append(x_batch.numpy())
        y_list.append(y_batch.numpy())
        collected += len(x_batch)
        if collected >= num_samples:
            break
    if not x_list:
        raise ValueError("Dataset loader returned no batches.")
    x = np.concatenate(x_list)[:num_samples]
    y = np.concatenate(y_list)[:num_samples]
    return x, y
