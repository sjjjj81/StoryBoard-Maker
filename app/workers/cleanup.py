"""Cleanup utilities for temporary files and job outputs."""

import os
import time
import logging
from pathlib import Path
from typing import Optional

from app.workers.registry import get_job_registry
from app.workers.models import JobStatus

logger = logging.getLogger(__name__)

# Default TTL values (in seconds)
UPLOAD_TTL = 3600          # 1 hour for temp uploads
RESULT_TTL = 86400         # 24 hours for completed results
JOB_TTL = 172800           # 48 hours for job records


def cleanup_temp_uploads(temp_dir: str, max_age_seconds: int = UPLOAD_TTL) -> int:
    """Remove temporary upload files older than max_age_seconds."""
    temp_path = Path(temp_dir)
    if not temp_path.exists():
        return 0

    removed = 0
    now = time.time()
    for item in temp_path.iterdir():
        if not item.is_file():
            continue
        try:
            if now - item.stat().st_mtime > max_age_seconds:
                item.unlink()
                removed += 1
                logger.info("Removed temp upload: %s", item)
        except Exception as e:
            logger.warning("Failed to remove %s: %s", item, e)

    return removed


def cleanup_result_outputs(results_dir: str, frames_dir: str, max_age_seconds: int = RESULT_TTL) -> int:
    """Preserve completed results permanently. No automatic deletion of transcription outputs or extracted frames.

    Args:
        results_dir: Directory containing transcription outputs
        frames_dir: Directory containing extracted frames
        max_age_seconds: Ignored - completed outputs are retained permanently

    Returns:
        Always returns 0 (nothing removed)
    """
    # Completed transcription outputs and extracted frames are retained permanently.
    # User must explicitly delete outputs they no longer need.
    # Temporary uploads (cleanup_temp_uploads) and job records (cleanup_job_registry)
    # still have their own TTL policies.
    logger.debug("Skipping result output cleanup - outputs are retained permanently")
    return 0


def cleanup_job_registry(max_age_seconds: int = JOB_TTL) -> int:
    """Remove completed/failed/cancelled jobs older than max_age_seconds."""
    from app.workers.registry import get_job_registry
    registry = get_job_registry()
    return registry.clear_completed_jobs(max_age_seconds)


def run_all_cleanup(
    temp_dir: str = None,
    results_dir: str = None,
    frames_dir: str = None,
    upload_ttl: int = UPLOAD_TTL,
    result_ttl: int = RESULT_TTL,
    job_ttl: int = JOB_TTL
) -> dict:
    """Run all cleanup tasks and return summary."""
    from app import create_app
    from app.config import config_by_name
    import os

    # Get config from app
    app = create_app()
    with app.app_context():
        config = config_by_name.get('development')

    if temp_dir is None:
        temp_dir = app.config.get('TEMP_DIR', 'data/temp')
    if results_dir is None:
        results_dir = app.config.get('TRANSCRIPTS_DIR', 'outputs/transcripts')
    if frames_dir is None:
        frames_dir = app.config.get('FRAMES_DIR', 'outputs/extracted_frames')

    summary = {
        'temp_uploads_removed': cleanup_temp_uploads(temp_dir, upload_ttl),
        'results_removed': cleanup_result_outputs(results_dir, frames_dir, result_ttl),
        'jobs_removed': cleanup_job_registry(job_ttl),
    }

    logger.info("Cleanup summary: %s", summary)
    return summary


if __name__ == '__main__':
    import logging
    logging.basicConfig(level=logging.INFO)
    summary = run_all_cleanup()
    print(summary)