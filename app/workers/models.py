"""Job models and state definitions."""

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class JobType(str, Enum):
    TRANSCRIBE = "transcribe"
    EXTRACT = "extract"


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Job:
    """Represents a background job."""
    job_id: str
    job_type: JobType
    status: JobStatus = JobStatus.QUEUED
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    progress: int = 0
    stage: str = ""
    result: Optional[dict] = None
    error: Optional[str] = None
    input_filename: Optional[str] = None
    temp_path: Optional[str] = None
    model: str = "medium"  # transcription model
    interval: float = 5.0  # frame extraction interval

    def to_dict(self) -> dict:
        """Convert job to dictionary for API responses."""
        return {
            "job_id": self.job_id,
            "job_type": self.job_type.value,
            "status": self.status.value,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "progress": self.progress,
            "stage": self.stage,
            "result": self.result,
            "error": self.error,
            "input_filename": self.input_filename,
        }

    def mark_running(self, stage: str = "") -> None:
        self.status = JobStatus.RUNNING
        self.started_at = time.time()
        self.stage = stage

    def mark_completed(self, result: dict) -> None:
        self.status = JobStatus.COMPLETED
        self.completed_at = time.time()
        self.progress = 100
        self.stage = "Completed"
        self.result = result

    def mark_failed(self, error: str) -> None:
        self.status = JobStatus.FAILED
        self.completed_at = time.time()
        self.stage = "Failed"
        self.error = error

    def mark_cancelled(self) -> None:
        self.status = JobStatus.CANCELLED
        self.completed_at = time.time()
        self.stage = "Cancelled"

    def update_progress(self, progress: int, stage: str) -> None:
        self.progress = max(0, min(100, progress))
        self.stage = stage