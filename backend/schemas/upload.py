from pydantic import BaseModel, Field
from typing import Any


class ModelUploadResponse(BaseModel):
    model_id:    str
    filename:    str
    size_bytes:  int
    path:        str
    message:     str


class DatasetUploadResponse(BaseModel):
    dataset_id:  str
    filename:    str
    size_bytes:  int
    num_files:   int
    path:        str
    message:     str


class ConfigUploadResponse(BaseModel):
    config_id:   str
    task:        str
    num_classes: int
    input_shape: list[int]
    framework:   str
    path:        str
    message:     str


class UploadedAsset(BaseModel):
    id:          str
    type:        str    # model | dataset | config
    filename:    str
    size_bytes:  int
    uploaded_at: str
    path:        str


class UploadListResponse(BaseModel):
    models:   list[UploadedAsset]
    datasets: list[UploadedAsset]
    configs:  list[UploadedAsset]
    total:    int
