"""Job runner with ThreadPoolExecutor and GPU serialization."""

import logging
import threading
from concurrent.futures import ThreadPoolExecutor, Future
from typing import Callable, Any

from app.workers.registry import get_job_registry
from app.workers.models import Job, JobStatus
from app.services.model_manager import ModelManager

logger = logging.getLogger(__name__)


class JobRunner:
    """Manages background job execution with GPU serialization."""

    def __init__(self, model_manager: ModelManager, max_workers: int = 2):
        self._model_manager = model_manager
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
        self._gpu_semaphore = model_manager.gpu_lock  # Reuse existing GPU lock
        self._shutdown = False
        self._futures: dict[str, Future] = {}
        self._futures_lock = threading.Lock()

    def submit(self, job: Job, job_fn: Callable[[Job], Any]) -> None:
        """Submit a job for execution."""
        if job.status != job.status.__class__.QUEUED:
            raise ValueError(f"Job {job.job_id} is not in QUEUED state")

        future = self._executor.submit(self._run_job, job, job_fn)
        with self._futures_lock:
            self._futures[job.job_id] = future

    def _run_job(self, job: Job, job_fn: Callable[[Job], Any]) -> None:
        """Run a job with proper error handling and GPU serialization."""
        try:
            job_fn(job)
        except Exception as exc:
            logger.exception("Job %s failed: %s", job.job_id, exc)
            if job.status != job.status.__class__.CANCELLED:
                job.mark_failed(str(exc))
        finally:
            # Clean up future reference
            with self._futures_lock:
                self._futures.pop(job.job_id, None)

    def run_transcription_job(self, job: Job) -> None:
        """Run a transcription job with GPU serialization."""
        def _run(job: Job) -> None:
            self._run_transcription_job(job)

        self.submit(job, _run)

    def _run_transcription_job(self, job: Job) -> None:
        """Execute a transcription job with GPU serialization."""
        from app.services.transcription_service import TranscriptionService
        from app.services.sentence_builder import build_sentences_from_result
        from app.services.export_service import ExportService
        from app.services.transcription_errors import TranscriptionFailureError

        registry = get_job_registry()
        job = registry.get_job(job.job_id)
        if not job:
            return

        job.mark_running("Validating media")

        # Create services
        tx_service = TranscriptionService(self._model_manager)
        export_service = ExportService()

        temp_path = job.temp_path
        input_filename = job.input_filename
        job.input_filename = job.input_filename

        try:
            job.update_progress(5, "Loading model")
            # Determine model from job metadata or use default
            # For now, use default model from config
            model_name = "medium"  # Could be stored in job metadata

            job.update_progress(10, "Transcribing")
            # Run transcription with GPU lock
            with self._gpu_semaphore:
                result = tx_service.transcribe(job.temp_path, model_name="medium")

            job.update_progress(60, "Building sentences")
            sentences = build_sentences_from_result(result)

            job.update_progress(80, "Generating exports")
            exported = export_service.export_all(result, sentences)

            job.update_progress(95, "Finalizing")
            result_dict = {
                "input_filename": job.input_filename,
                "model": result.model,
                "language": result.language,
                "duration": result.duration,
                "segments": len(result.segments),
                "words": len(result.words),
                "sentences": len(sentences),
                "exports": {fmt: str(path) for fmt, path in exported.items()},
                "output_directory": str(list(exported.values())[0].parent) if exported else "",
            }

            job.mark_completed(result_dict)

        except Exception as exc:
            if job.status != job.__class__.CANCELLED:
                job.mark_failed(str(exc))
            raise

    def run_extraction_job(self, job: Job) -> None:
        """Run a frame extraction job."""
        def _run(job: Job) -> None:
            self._run_extraction_job(job)

        self.submit(job, _run)

    def _run_extraction_job(self, job: Job) -> None:
        """Execute a frame extraction job."""
        from app.services.frame_extractor import extract_frames
        from app.services.transcription_errors import TranscriptionFailureError

        registry = get_job_registry()
        job = registry.get_job(job.job_id)
        if not job:
            return

        job.mark_running("Validating media")

        try:
            job.update_progress(10, "Validating media")

            job.update_progress(20, "Reading video metadata")

            # Determine interval from job metadata or use default
            interval = 5.0  # Default, could be stored in job metadata

            job.update_progress(30, "Extracting frames")

            # Run extraction (no GPU lock needed)
            result = extract_frames(
                video_path=job.temp_path,
                interval=5.0,
            )

            job.update_progress(80, "Processing frames")

            result_dict = {
                "input_filename": job.input_filename,
                "interval": result.interval,
                "video_width": result.video_width,
                "video_height": result.video_height,
                "fps": result.fps,
                "duration": result.duration,
                "extracted_frames": result.extracted_frames,
                "frame_count": result.frame_count,
                "output_directory": result.output_directory,
                "frames": [f.to_dict() for f in result.frames],
            }

            job.mark_completed(result_dict)

        except Exception as exc:
            if job.status != job.__class__.CANCELLED:
                job.mark_failed(str(exc))
            raise

    def cancel_job(self, job_id: str) -> bool:
        """Cancel a job if it hasn't started yet."""
        from app.workers.models import JobStatus
        registry = get_job_registry()
        job = registry.get_job(job_id)
        if not job:
            return False

        if job.status == JobStatus.QUEUED:
            job.mark_cancelled()
            return True
        return False

    def get_future(self, job_id: str) -> Future | None:
        """Get the future for a job."""
        with self._futures_lock:
            return self._futures.get(job_id)

    def shutdown(self, wait: bool = True) -> None:
        """Shutdown the executor."""
        self._shutdown = True
        self._executor.shutdown(wait=wait)


# Global runner instance (initialized in app factory)
_runner = None


def get_job_runner() -> JobRunner | None:
    return _runner


def init_job_runner(model_manager: ModelManager, max_workers: int = 2) -> JobRunner:
    global _runner
    _runner = JobRunner(model_manager, max_workers)
    return _runner