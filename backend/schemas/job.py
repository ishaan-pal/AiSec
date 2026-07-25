from pydantic import BaseModel
from typing import Any


class JobQueued(BaseModel):
    """Returned immediately when a job is submitted."""
    job_id:   str
    status:   str = "queued"
    message:  str = "Job queued successfully. Poll /api/v1/job/{job_id} for status."


class JobStatus(BaseModel):
    """Returned when polling job status."""
    job_id:   str
    status:   str        # queued | running | complete | failed
    progress: str | None = None
    message:  str | None = None
    result:   Any | None = None   # full report when complete
