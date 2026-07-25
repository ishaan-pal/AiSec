from pydantic import BaseModel, Field


class DefendRequest(BaseModel):
    """
    Request body for POST /defend.
    All fields optional — defaults fall back to config.yaml.
    """
    attack_name:  str   = Field(default="pgd",  description="Attack to use for before/after eval during training")
    defense_name: str | None = Field(default=None, description="Defense registry key; default from config")
    num_samples:  int   = Field(default=512,  ge=64, le=10000)
    nb_epochs:    int   = Field(default=10,   ge=1,  le=100)
    model_id:     str | None = Field(default=None, description="ID from POST /upload/model")
    dataset_id:   str | None = Field(default=None, description="ID from POST /upload/dataset")
    config_id:    str | None = Field(default=None, description="ID from POST /upload/config")


class BeforeAfter(BaseModel):
    clean_accuracy_before:          float
    clean_accuracy_after:           float
    adversarial_accuracy_before:    float
    adversarial_accuracy_after:     float
    attack_success_rate_before:     float
    attack_success_rate_after:      float
    vulnerability_before:           str
    vulnerability_after:            str
    robustness_gain:                float   # adversarial_after - adversarial_before


class DefendResponse(BaseModel):
    job_id:               str
    timestamp:            str
    attack_used:          str
    epochs_trained:       int
    hardened_model_path:  str
    report_path:          str
    comparison:           BeforeAfter
