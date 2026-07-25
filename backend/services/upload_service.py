import os
import uuid
import json
import zipfile
import shutil
from pathlib import Path
from datetime import datetime, timezone
from fastapi import UploadFile, HTTPException
from backend.core.config import get_settings
from backend.core.logging_config import get_logger

logger = get_logger(__name__)

# Allowed file extensions per upload type
ALLOWED_MODEL_EXTENSIONS   = {".pth", ".pt", ".safetensors"}
ALLOWED_DATASET_EXTENSIONS = {".zip"}
ALLOWED_CONFIG_EXTENSIONS  = {".json"}

# Max file sizes (override via env for deployment)
MAX_MODEL_SIZE_MB   = int(os.getenv("AISEC_MAX_MODEL_SIZE_MB", "500"))
MAX_DATASET_SIZE_MB = int(os.getenv("AISEC_MAX_DATASET_SIZE_MB", "2048"))
MAX_CONFIG_SIZE_KB  = int(os.getenv("AISEC_MAX_CONFIG_SIZE_KB", "100"))


def _new_upload_id() -> str:
    return str(uuid.uuid4())


class UploadService:
    """
    Handles all file uploads.
    Validates, stores, and indexes uploaded assets.
    Never touches model inference or attacks directly.
    """

    def __init__(self) -> None:
        self.settings  = get_settings()
        self.base_dir  = self.settings.paths.uploads
        self.model_dir   = self.base_dir / "models"
        self.dataset_dir = self.base_dir / "datasets"
        self.config_dir  = self.base_dir / "configs"
        self._init_dirs()

    def _init_dirs(self) -> None:
        for d in [self.model_dir, self.dataset_dir, self.config_dir]:
            d.mkdir(parents=True, exist_ok=True)
        # Upload index lives in SQL database (see backend/db/repository.py)

    # ─────────────────────────────────────────────
    # Model upload
    # ─────────────────────────────────────────────

    async def upload_model(self, file: UploadFile, user_id: str | None = None) -> dict:
        self._validate_extension(file.filename, ALLOWED_MODEL_EXTENSIONS, "model")
        content = await file.read()
        self._validate_size(len(content), MAX_MODEL_SIZE_MB * 1024 * 1024, "model")

        model_id  = _new_upload_id()
        suffix    = Path(file.filename).suffix
        save_path = self.model_dir / f"{model_id}{suffix}"

        save_path.write_bytes(content)
        logger.info(f"[UploadService] Model saved → {save_path}")

        # Validate it actually loads as a PyTorch model
        self._validate_pytorch_model(save_path)

        entry = {
            "id":          model_id,
            "type":        "model",
            "filename":    file.filename,
            "size_bytes":  len(content),
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
            "path":        str(save_path),
        }
        self._add_to_index("models", model_id, entry, user_id)

        return {
            "model_id":   model_id,
            "filename":   file.filename,
            "size_bytes": len(content),
            "path":       str(save_path),
            "message":    "Model uploaded and validated successfully.",
        }

    # ─────────────────────────────────────────────
    # Dataset upload
    # ─────────────────────────────────────────────

    async def upload_dataset(self, file: UploadFile, user_id: str | None = None) -> dict:
        self._validate_extension(file.filename, ALLOWED_DATASET_EXTENSIONS, "dataset")
        content = await file.read()
        self._validate_size(len(content), MAX_DATASET_SIZE_MB * 1024 * 1024, "dataset")

        dataset_id   = _new_upload_id()
        zip_path     = self.dataset_dir / f"{dataset_id}.zip"
        extract_path = self.dataset_dir / dataset_id

        zip_path.write_bytes(content)

        # Extract and validate ZIP structure
        num_files = self._extract_and_validate_dataset(zip_path, extract_path)

        logger.info(f"[UploadService] Dataset extracted → {extract_path} ({num_files} files)")

        entry = {
            "id":          dataset_id,
            "type":        "dataset",
            "filename":    file.filename,
            "size_bytes":  len(content),
            "num_files":   num_files,
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
            "path":        str(extract_path),
        }
        self._add_to_index("datasets", dataset_id, entry, user_id)

        return {
            "dataset_id":  dataset_id,
            "filename":    file.filename,
            "size_bytes":  len(content),
            "num_files":   num_files,
            "path":        str(extract_path),
            "message":     f"Dataset uploaded and extracted successfully. {num_files} files found.",
        }

    # ─────────────────────────────────────────────
    # Config upload
    # ─────────────────────────────────────────────

    async def upload_config(self, file: UploadFile, user_id: str | None = None) -> dict:
        self._validate_extension(file.filename, ALLOWED_CONFIG_EXTENSIONS, "config")
        content = await file.read()
        self._validate_size(len(content), MAX_CONFIG_SIZE_KB * 1024, "config")

        try:
            config_data = json.loads(content.decode("utf-8"))
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Config file is not valid JSON.")

        # Validate required fields
        config_data = self._validate_config(config_data)

        config_id   = _new_upload_id()
        save_path   = self.config_dir / f"{config_id}.json"
        save_path.write_text(json.dumps(config_data, indent=2))

        logger.info(f"[UploadService] Config saved → {save_path}")

        entry = {
            "id":          config_id,
            "type":        "config",
            "filename":    file.filename,
            "size_bytes":  len(content),
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
            "path":        str(save_path),
            **config_data,
        }
        self._add_to_index("configs", config_id, entry, user_id)

        return {
            "config_id":   config_id,
            "task":        config_data["task"],
            "num_classes": config_data["num_classes"],
            "input_shape": config_data["input_shape"],
            "framework":   config_data["framework"],
            "path":        str(save_path),
            "message":     "Config uploaded and validated successfully.",
        }

    # ─────────────────────────────────────────────
    # List uploads
    # ─────────────────────────────────────────────

    def list_uploads(self, user_id: str | None = None) -> dict:
        from backend.db import list_uploads_response
        return list_uploads_response(user_id)

    def get_model_path(self, model_id: str) -> Path:
        from backend.db import get_upload
        entry = get_upload("models", model_id)
        if not entry:
            raise HTTPException(status_code=404, detail=f"Model '{model_id}' not found.")
        return Path(entry["path"])

    def get_dataset_path(self, dataset_id: str) -> Path:
        from backend.db import get_upload
        entry = get_upload("datasets", dataset_id)
        if not entry:
            raise HTTPException(status_code=404, detail=f"Dataset '{dataset_id}' not found.")
        return Path(entry["path"])

    def get_config(self, config_id: str) -> dict:
        from backend.db import get_upload
        entry = get_upload("configs", config_id)
        if not entry:
            raise HTTPException(status_code=404, detail=f"Config '{config_id}' not found.")
        path = Path(entry["path"])
        with open(path) as f:
            return json.load(f)

    # ─────────────────────────────────────────────
    # Private helpers
    # ─────────────────────────────────────────────

    @staticmethod
    def _validate_extension(
        filename: str,
        allowed: set[str],
        upload_type: str,
    ) -> None:
        suffix = Path(filename).suffix.lower()
        if suffix not in allowed:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid {upload_type} format '{suffix}'. Allowed: {allowed}",
            )

    @staticmethod
    def _validate_size(size: int, max_size: int, upload_type: str) -> None:
        if size > max_size:
            raise HTTPException(
                status_code=413,
                detail=f"{upload_type} too large. Max: {max_size // (1024*1024)}MB",
            )

    @staticmethod
    def _validate_pytorch_model(path: Path) -> None:
        """Verify the file loads as a valid PyTorch state dict."""
        try:
            import torch
            state = torch.load(path, map_location="cpu", weights_only=True)
            if not isinstance(state, dict):
                raise ValueError("Not a valid state dict.")
        except Exception as e:
            path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=400,
                detail=f"Invalid PyTorch model file: {str(e)}"
            )

    @staticmethod
    def _extract_and_validate_dataset(
        zip_path: Path,
        extract_path: Path,
    ) -> int:
        """
        Extract ZIP and count valid image files.
        Expected structure:
            dataset.zip/
              class_name_1/image1.jpg
              class_name_2/image2.jpg
        or flat:
              image1.jpg
              image2.jpg
        """
        ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff"}

        if not zipfile.is_zipfile(zip_path):
            zip_path.unlink(missing_ok=True)
            raise HTTPException(status_code=400, detail="Uploaded file is not a valid ZIP.")

        # Security: prevent zip slip attacks
        with zipfile.ZipFile(zip_path, "r") as zf:
            for member in zf.namelist():
                if ".." in member or member.startswith("/"):
                    zip_path.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=400,
                        detail="ZIP contains unsafe paths."
                    )
            zf.extractall(extract_path)

        # Count valid image files
        num_files = sum(
            1 for f in extract_path.rglob("*")
            if f.is_file() and f.suffix.lower() in ALLOWED_IMAGE_EXTENSIONS
        )

        if num_files == 0:
            shutil.rmtree(extract_path, ignore_errors=True)
            zip_path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=400,
                detail="ZIP contains no valid image files (.jpg, .png, .bmp, .tiff)."
            )

        return num_files

    @staticmethod
    def _validate_config(data: dict) -> dict:
        """
        Validate and normalize the user config.
        Required fields enforced here — not scattered across codebase.
        """
        required = ["task", "num_classes", "input_shape", "framework"]
        missing  = [f for f in required if f not in data]
        if missing:
            raise HTTPException(
                status_code=400,
                detail=f"Config missing required fields: {missing}"
            )

        # Validate task
        supported_tasks = {"image_classification", "text_classification", "audio_classification"}
        if data["task"] not in supported_tasks:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported task '{data['task']}'. Supported: {supported_tasks}"
            )

        # Validate framework
        supported_frameworks = {"pytorch"}
        if data["framework"] not in supported_frameworks:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported framework '{data['framework']}'. Supported: {supported_frameworks}"
            )

        # Validate input_shape
        if not isinstance(data["input_shape"], list) or len(data["input_shape"]) < 2:
            raise HTTPException(
                status_code=400,
                detail="input_shape must be a list of at least 2 integers e.g. [3, 32, 32]"
            )

        # Validate num_classes
        if not isinstance(data["num_classes"], int) or data["num_classes"] < 2:
            raise HTTPException(
                status_code=400,
                detail="num_classes must be an integer >= 2"
            )

        # Set defaults for optional fields
        data.setdefault("normalization_mean", [0.485, 0.456, 0.406])
        data.setdefault("normalization_std",  [0.229, 0.224, 0.225])
        data.setdefault("class_labels",       [])

        return data

    def _add_to_index(self, category: str, key: str, entry: dict, user_id: str | None = None) -> None:
        from backend.db import record_upload
        record_upload(category, entry, user_id=user_id)
