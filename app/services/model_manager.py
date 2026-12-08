"""Local Whisper model discovery, lazy loading, caching, and GPU serialization."""

import logging
import os
import threading

from app.services.media_validation import REQUIRED_MODEL_FILES
from app.services.transcription_errors import (
    CudaError,
    ModelLoadError,
    ModelNotFoundError,
)

logger = logging.getLogger(__name__)

SUPPORTED_MODELS = ("tiny", "medium")

# Tested configurations for the RTX 2050 (4 GB VRAM).
MODEL_CONFIGS = {
    "tiny": {
        "device": "cuda",
        "compute_type": "float16",
    },
    "medium": {
        "device": "cuda",
        "compute_type": "int8_float16",
    },
}


def _snapshot_dir(models_dir, model_name):
    """Return the snapshot directory for *model_name*, or None if absent.

    Resolves the HuggingFace cache layout without hardcoding a snapshot hash:
    prefers the ``refs/main`` pointer, falls back to the newest snapshot.
    """
    model_dir = os.path.join(models_dir, f"models--Systran--faster-whisper-{model_name}")
    if not os.path.isdir(model_dir):
        return None

    refs_main = os.path.join(model_dir, "refs", "main")
    if os.path.isfile(refs_main):
        with open(refs_main, "r", encoding="utf-8") as fh:
            snapshot_hash = fh.read().strip()
        snapshot = os.path.join(model_dir, "snapshots", snapshot_hash)
        if os.path.isdir(snapshot):
            return snapshot

    snapshots_root = os.path.join(model_dir, "snapshots")
    if os.path.isdir(snapshots_root):
        candidates = [
            os.path.join(snapshots_root, name)
            for name in os.listdir(snapshots_root)
            if os.path.isdir(os.path.join(snapshots_root, name))
        ]
        if candidates:
            candidates.sort(key=lambda p: os.path.getmtime(p), reverse=True)
            return candidates[0]

    return None


def discover_models(models_dir):
    """Discover available local models.

    Returns a dict mapping model name -> snapshot directory path for every
    model whose snapshot contains all required files.
    """
    discovered = {}
    for model_name in SUPPORTED_MODELS:
        snapshot = _snapshot_dir(models_dir, model_name)
        if snapshot is None:
            continue
        missing = [f for f in REQUIRED_MODEL_FILES if not os.path.isfile(os.path.join(snapshot, f))]
        if missing:
            logger.warning(
                "Model '%s' snapshot at %s is incomplete: missing %s",
                model_name, snapshot, missing,
            )
            continue
        discovered[model_name] = snapshot
    return discovered


class ModelManager:
    """Lazy-loads, caches, and serializes Whisper model instances."""

    def __init__(self, models_dir, config=None):
        self._models_dir = models_dir
        self._config = config or {}
        self._loaded = {}
        self._lock = threading.Lock()
        self._gpu_lock = threading.Lock()

    @property
    def models_dir(self):
        return self._models_dir

    def available_models(self):
        """Return the set of model names present and complete on disk."""
        return set(discover_models(self._models_dir).keys())

    def is_available(self, model_name):
        return model_name in self.available_models()

    def is_loaded(self, model_name):
        return model_name in self._loaded

    def model_path(self, model_name):
        """Return the snapshot directory for *model_name* or raise."""
        snapshot = _snapshot_dir(self._models_dir, model_name)
        if snapshot is None:
            raise ModelNotFoundError(
                f"Model '{model_name}' is not present in {self._models_dir}. "
                f"Available models: {sorted(self.available_models())}"
            )
        missing = [f for f in REQUIRED_MODEL_FILES if not os.path.isfile(os.path.join(snapshot, f))]
        if missing:
            raise ModelNotFoundError(
                f"Model '{model_name}' snapshot at {snapshot} is incomplete: missing {missing}."
            )
        return snapshot

    def get_model(self, model_name):
        """Return a cached model instance, loading it lazily if needed."""
        if model_name not in SUPPORTED_MODELS:
            raise ModelNotFoundError(
                f"Unsupported model '{model_name}'. Supported: {list(SUPPORTED_MODELS)}"
            )

        with self._lock:
            if model_name in self._loaded:
                return self._loaded[model_name]

            model_path = self.model_path(model_name)
            cfg = dict(MODEL_CONFIGS[model_name])
            cfg.update(self._config.get(model_name, {}))

            logger.info(
                "Loading model '%s' from %s (device=%s, compute_type=%s)",
                model_name, model_path, cfg["device"], cfg["compute_type"],
            )

            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:
                raise ModelLoadError(
                    "faster-whisper is not importable in the current environment."
                ) from exc

            try:
                with self._gpu_lock:
                    model = WhisperModel(
                        model_path,
                        device=cfg["device"],
                        compute_type=cfg["compute_type"],
                        download_root=self._models_dir,
                    )
            except Exception as exc:
                msg = str(exc).lower()
                if "cuda" in msg or "cudnn" in msg or "gpu" in msg:
                    raise CudaError(
                        f"CUDA initialization failed while loading model '{model_name}': {exc}"
                    ) from exc
                raise ModelLoadError(
                    f"Failed to load model '{model_name}' from {model_path}: {exc}"
                ) from exc

            self._loaded[model_name] = model
            logger.info("Model '%s' loaded and cached.", model_name)
            return model

    def unload_model(self, model_name):
        """Remove a cached model instance to free GPU memory."""
        with self._lock:
            if model_name in self._loaded:
                del self._loaded[model_name]
                return True
        return False

    def unload_all(self):
        with self._lock:
            self._loaded.clear()

    @property
    def gpu_lock(self):
        """Expose the serialization lock for the transcription service."""
        return self._gpu_lock