"""Thread-safe in-memory job registry."""

import threading
import uuid
from typing import Optional

from app.workers.models import Job, JobType, JobStatus


class JobRegistry:
    """Thread-safe in-memory job registry."""

    def __init__(self):
        self._jobs: dict[str, Job] = {}
        self._lock = threading.RLock()

    def create_job(self, job_type: JobType, input_filename: str, temp_path: str) -> str:
        """Create a new job and return its ID."""
        job_id = str(uuid.uuid4())
        job = Job(
            job_id=job_id,
            job_type=job_type,
            input_filename=input_filename,
            temp_path=temp_path,
        )
        with self._lock:
            self._jobs[job_id] = job
        return job_id

    def get_job(self, job_id: str) -> Optional[Job]:
        """Get a job by ID."""
        with self._lock:
            return self._jobs.get(job_id)

    def remove_job(self, job_id: str) -> bool:
        """Remove a job from the registry."""
        with self._lock:
            if job_id in self._jobs:
                del self._jobs[job_id]
                return True
        return False

    def list_jobs(self, status: str = None) -> list:
        """List all jobs, optionally filtered by status."""
        with self._lock:
            jobs = list(self._jobs.values())
        if status:
            jobs = [j for j in jobs if j.status.value == status]
        # Sort by creation time, newest first
        jobs.sort(key=lambda j: j.created_at, reverse=True)
        return jobs

    def get_jobs_by_status(self, status: JobStatus) -> list:
        """Get all jobs with a specific status."""
        with self._lock:
            return [j for j in self._jobs.values() if j.status == status]

    def clear_completed_jobs(self, max_age_seconds: int = 86400) -> int:
        """Remove completed/failed jobs older than max_age_seconds."""
        import time
        now = time.time()
        removed = 0
        with self._lock:
            to_remove = []
            for job_id, job in self._jobs.items():
                if job.status in (JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED):
                    if job.completed_at and (time.time() - job.completed_at) > max_age_seconds:
                        to_remove.append(job_id)
            for job_id in to_remove:
                del self._jobs[job_id]
                removed += 1
        return removed


# Global registry instance
_job_registry = JobRegistry()


def get_job_registry() -> JobRegistry:
    """Get the global job registry instance."""
    return _job_registry