from fastapi import APIRouter, UploadFile, File, Request
from backend.schemas.upload import (
    ModelUploadResponse,
    DatasetUploadResponse,
    ConfigUploadResponse,
    UploadListResponse,
)
from backend.services.upload_service import UploadService
from backend.core.logging_config import get_logger
from backend.core.auth import get_request_user_id

logger         = get_logger(__name__)
upload_router  = APIRouter()
upload_service = UploadService()


@upload_router.post("/model", response_model=ModelUploadResponse)
async def upload_model(request: Request, file: UploadFile = File(...)) -> ModelUploadResponse:
    """
    Upload a PyTorch model (.pth or .safetensors).
    Returns a model_id to reference in /evaluate requests.
    """
    logger.info(f"Model upload | filename={file.filename}")
    result = await upload_service.upload_model(file, user_id=get_request_user_id(request))
    return ModelUploadResponse(**result)


@upload_router.post("/dataset", response_model=DatasetUploadResponse)
async def upload_dataset(request: Request, file: UploadFile = File(...)) -> DatasetUploadResponse:
    """
    Upload a dataset as a ZIP file.
    Expected structure: class_name/image.jpg or flat images.
    Returns a dataset_id to reference in /evaluate requests.
    """
    logger.info(f"Dataset upload | filename={file.filename}")
    result = await upload_service.upload_dataset(file, user_id=get_request_user_id(request))
    return DatasetUploadResponse(**result)


@upload_router.post("/config", response_model=ConfigUploadResponse)
async def upload_config(request: Request, file: UploadFile = File(...)) -> ConfigUploadResponse:
    """
    Upload a JSON config describing your model.

    Required fields:
    - task: image_classification | text_classification | audio_classification
    - num_classes: integer >= 2
    - input_shape: list e.g. [3, 32, 32]
    - framework: pytorch

    Optional fields:
    - normalization_mean: list of floats
    - normalization_std: list of floats
    - class_labels: list of strings
    """
    logger.info(f"Config upload | filename={file.filename}")
    result = await upload_service.upload_config(file, user_id=get_request_user_id(request))
    return ConfigUploadResponse(**result)


@upload_router.get("", response_model=UploadListResponse)
def list_uploads(request: Request) -> UploadListResponse:
    """List uploaded models, datasets and configs from database."""
    result = upload_service.list_uploads(user_id=get_request_user_id(request))
    return UploadListResponse(**result)
