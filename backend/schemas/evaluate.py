from pydantic import BaseModel, Field
from typing import Any


class EvaluateRequest(BaseModel):
    """
    Request body for POST /evaluate.
    Option A: use platform defaults (config.yaml)
    Option B: use uploaded model + dataset + config
    """
    # Option A — platform defaults
    model_name:   str | None = Field(default=None)
    dataset_name: str | None = Field(default=None)
    attacks:      list[str] | None = Field(default=None)
    num_samples:  int = Field(default=256, ge=1, le=10000)
    job_id:       str | None = Field(default=None)

    # Option B — user uploads
    model_id:     str | None = Field(default=None, description="ID from POST /upload/model")
    dataset_id:   str | None = Field(default=None, description="ID from POST /upload/dataset")
    config_id:    str | None = Field(default=None, description="ID from POST /upload/config")


class AttackSummary(BaseModel):
    attack:                   str
    epsilon:                  float
    clean_accuracy:           float
    adversarial_accuracy:     float
    attack_success_rate:      float
    vulnerability_score:      str
    total_samples:            int
    misclassified_clean:      int
    misclassified_adversarial: int
    saved_samples:            int
    extra:                    dict[str, Any] = {}


class ReportSummary(BaseModel):
    overall_vulnerability: str
    num_attacks_run:       int
    total_samples:         int
    worst_attack:          str
    clean_accuracy:        float


class EvaluateResponse(BaseModel):
    job_id:      str
    status:      str
    message:     str


class ReportResponse(BaseModel):
    job_id:      str
    timestamp:   str
    config:      dict[str, Any]
    summary:     ReportSummary
    attacks:     list[dict[str, Any]]


class HealthResponse(BaseModel):
    status:          str
    pytorch_version: str
    cuda_available:  bool
    gpu:             str | None
    vram_gb:         float | None
    registered:      dict[str, list[str]]
    firebase_auth:   bool = False


class PlatformStatsResponse(BaseModel):
    firebase_auth:   bool
    database:        str
    jobs_total:      int
    uploads_total:   int
    jobs_complete:   int
    jobs_failed:     int
    jobs_running:    int
