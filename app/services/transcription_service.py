"""Transcription service using the local Whisper models."""

import logging
import os
from dataclasses import dataclass, field
from typing import Any, Optional

from app.services.media_validation import validate_input_file
from app.services.model_manager import ModelManager
from app.services.transcription_errors import (
    CudaError,
    InputValidationError,
    TranscriptionFailureError,
)

logger = logging.getLogger(__name__)


@dataclass
class TranscriptionResult:
    """Structured transcription result preserving all timing information."""

    filename: str
    model: str
    language: str
    duration: Optional[float]
    segments: list[dict[str, Any]] = field(default_factory=list)
    words: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self):
        if self.duration is None and self.segments:
            self.duration = max((s.get("end", 0) for s in self.segments), default=0)


class TranscriptionService:
    """Service for transcribing local audio/video files using faster-whisper."""

    def __init__(self, model_manager: ModelManager, config: Optional[dict] = None):
        self._model_manager = model_manager
        self._config = config or {}

    def _get_transcription_config(self) -> dict:
        """Build transcription configuration from defaults and overrides."""
        return {
            "language": self._config.get("language", "en"),
            "beam_size": self._config.get("beam_size", 5),
            "vad_filter": self._config.get("vad_filter", True),
            "word_timestamps": self._config.get("word_timestamps", True),
            "condition_on_previous_text": self._config.get("condition_on_previous_text", False),
        }

    def transcribe(self, file_path: str, model_name: Optional[str] = None) -> TranscriptionResult:
        """Transcribe a local audio/video file.

        Args:
            file_path: Absolute path to the media file.
            model_name: Optional model name ('tiny' or 'medium'). Uses default if not specified.

        Returns:
            TranscriptionResult with structured segments and word timestamps.

        Raises:
            InputValidationError: If file is missing or unsupported.
            ModelNotFoundError: If requested model is not available.
            CudaError: If GPU inference fails.
            TranscriptionFailureError: If transcription produces no usable output.
        """
        validate_input_file(file_path)

        if model_name is None:
            model_name = self._config.get("default_model", "medium")

        if not self._model_manager.is_available(model_name):
            available = sorted(self._model_manager.available_models())
            raise InputValidationError(
                f"Model '{model_name}' is not available locally. Available: {available}"
            )

        model = self._model_manager.get_model(model_name)
        tx_config = self._get_transcription_config()

        logger.info(
            "Starting transcription of %s with model '%s' (language=%s)",
            os.path.basename(file_path),
            model_name,
            tx_config["language"],
        )

        try:
            with self._model_manager.gpu_lock:
                segments_gen, info = model.transcribe(file_path, **tx_config)

            segments = []
            words = []

            for seg in segments_gen:
                seg_data = {
                    "id": seg.id,
                    "start": seg.start,
                    "end": seg.end,
                    "text": seg.text,
                    "avg_logprob": getattr(seg, "avg_logprob", None),
                    "compression_ratio": getattr(seg, "compression_ratio", None),
                    "no_speech_prob": getattr(seg, "no_speech_prob", None),
                }
                segments.append(seg_data)

                if seg.words:
                    for w in seg.words:
                        word_data = {
                            "word": w.word,
                            "start": w.start,
                            "end": w.end,
                            "probability": getattr(w, "probability", None),
                        }
                        words.append(word_data)

            if not segments:
                raise TranscriptionFailureError(
                    "Transcription completed but produced no segments. "
                    "The file may contain no speech or be in an unsupported language."
                )

            duration = info.duration if hasattr(info, "duration") else None
            result = TranscriptionResult(
                filename=os.path.basename(file_path),
                model=model_name,
                language=tx_config["language"],
                duration=duration,
                segments=segments,
                words=words,
            )

            logger.info(
                "Transcription completed: %d segments, %d words, duration=%.2fs",
                len(segments),
                len(words),
                result.duration or 0,
            )
            return result

        except Exception as exc:
            if isinstance(exc, (CudaError, InputValidationError, TranscriptionFailureError)):
                raise
            msg = str(exc).lower()
            if "cuda" in msg or "cudnn" in msg or "gpu" in msg:
                raise CudaError(f"CUDA inference failed: {exc}") from exc
            raise TranscriptionFailureError(f"Transcription failed: {exc}") from exc