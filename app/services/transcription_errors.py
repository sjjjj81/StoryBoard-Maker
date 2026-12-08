"""Application-level exceptions for the transcription pipeline."""


class TranscriptionError(Exception):
    """Base class for all transcription errors."""


class ModelNotFoundError(TranscriptionError):
    """Raised when a requested model is not present in the local cache."""


class ModelLoadError(TranscriptionError):
    """Raised when a local model cannot be loaded."""


class CudaError(TranscriptionError):
    """Raised when CUDA initialization or inference fails."""


class InputValidationError(TranscriptionError):
    """Raised when the input file is missing, unsupported, or unreadable."""


class TranscriptionFailureError(TranscriptionError):
    """Raised when transcription produces no usable output."""