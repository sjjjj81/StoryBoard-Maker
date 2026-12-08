"""Media format validation for the transcription pipeline."""

import os

from app.services.transcription_errors import InputValidationError

SUPPORTED_VIDEO_EXTENSIONS = {'.mp4', '.mkv', '.mov', '.avi', '.webm', '.m4v'}
SUPPORTED_AUDIO_EXTENSIONS = {'.mp3', '.wav', '.m4a', '.aac', '.flac', '.ogg'}

SUPPORTED_EXTENSIONS = SUPPORTED_VIDEO_EXTENSIONS | SUPPORTED_AUDIO_EXTENSIONS

REQUIRED_MODEL_FILES = ('model.bin', 'config.json', 'tokenizer.json', 'vocabulary.txt')

FRAME_EXTRACTION_VIDEO_EXTENSIONS = {'.mp4', '.mkv', '.mov', '.avi', '.webm'}


def get_extension(path):
    """Return the lowercase file extension, including the leading dot."""
    return os.path.splitext(path)[1].lower()


def is_supported_media(path):
    """Return True if the file extension is a supported audio or video format."""
    if not path:
        return False
    return get_extension(path) in SUPPORTED_EXTENSIONS


def is_video(path):
    """Return True if the file extension is a supported video format."""
    if not path:
        return False
    return get_extension(path) in SUPPORTED_VIDEO_EXTENSIONS


def is_audio(path):
    """Return True if the file extension is a supported audio format."""
    if not path:
        return False
    return get_extension(path) in SUPPORTED_AUDIO_EXTENSIONS


def validate_input_file(path):
    """Validate that *path* exists and has a supported media extension.

    Raises InputValidationError on failure.
    """
    if not path:
        raise InputValidationError('No input file provided.')
    if not isinstance(path, str):
        raise InputValidationError('Input path must be a string.')
    if not os.path.exists(path):
        raise InputValidationError(f'Input file does not exist: {path}')
    if not os.path.isfile(path):
        raise InputValidationError(f'Input path is not a file: {path}')
    if not is_supported_media(path):
        raise InputValidationError(
            f'Unsupported file format: {get_extension(path) or "(none)"}. '
            f'Supported formats: {sorted(SUPPORTED_EXTENSIONS)}'
        )
    return True