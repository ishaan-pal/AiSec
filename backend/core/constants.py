"""Central registry keys and modality defaults for a multi-framework pipeline."""

# Supported values (extend as new plugins register)
FRAMEWORKS = ("pytorch", "tensorflow", "onnx")
MODALITIES = ("image", "text", "audio", "tabular")
TASKS = (
    "image_classification",
    "text_classification",
    "audio_classification",
)

# Default plugin keys per modality — override via config model.adapter_key / dataset.loader_key
MODALITY_DEFAULTS: dict[str, dict[str, str]] = {
    "image": {
        "adapter": "image",
        "dataset_loader": "torchvision",
        "evaluator": "robustness",
    },
    "text": {
        "adapter": "text",
        "dataset_loader": "text",
        "evaluator": "robustness",
    },
    "audio": {
        "adapter": "audio",
        "dataset_loader": "audio",
        "evaluator": "robustness",
    },
}

# Dataset name → loader key overrides
DATASET_LOADER_OVERRIDES: dict[str, str] = {
    "custom": "imagefolder",
}
