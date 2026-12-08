"""Video frame extraction service using FFmpeg."""

import json
import logging
import os
import re
import subprocess
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from app.services.media_validation import is_video, validate_input_file
from app.services.transcription_errors import (
    InputValidationError,
    TranscriptionFailureError,
)

logger = logging.getLogger(__name__)

# Default and minimum extraction interval (seconds)
DEFAULT_INTERVAL = 5.0
MIN_INTERVAL = 1.0  # seconds - prevents excessive frame generation

# Supported video extensions for frame extraction
FRAME_EXTRACTION_VIDEO_EXTENSIONS = {'.mp4', '.mkv', '.mov', '.avi', '.webm'}


@dataclass
class FrameRecord:
    """Represents a single extracted frame."""
    frame_number: int
    timestamp: float  # seconds
    filename: str
    full_path: str
    width: Optional[int] = None
    height: Optional[int] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "frame_number": self.frame_number,
            "timestamp": round(self.timestamp, 2),
            "filename": self.filename,
            "full_path": self.full_path,
            "width": self.width,
            "height": self.height,
        }


@dataclass
class FrameExtractionResult:
    """Structured result of frame extraction."""
    input_filename: str
    output_directory: str
    interval: float
    video_width: Optional[int]
    video_height: Optional[int]
    fps: Optional[float]
    duration: Optional[float]
    frame_count: int
    extracted_frames: int
    frames: list[FrameRecord] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "input_filename": self.input_filename,
            "output_directory": self.output_directory,
            "interval": self.interval,
            "video_width": self.video_width,
            "video_height": self.video_height,
            "fps": self.fps,
            "duration": round(self.duration, 2) if self.duration else None,
            "frame_count": self.frame_count,
            "extracted_frames": self.extracted_frames,
            "frames": [f.to_dict() for f in self.frames],
        }


class FrameExtractor:
    """Service for extracting frames from video files at regular intervals."""

    def __init__(self, output_base_dir: str = "outputs/extracted_frames"):
        self.output_base_dir = Path(output_base_dir)

    def _validate_video_file(self, video_path: str) -> None:
        """Validate that the video file exists and has a supported extension."""
        validate_input_file(video_path)
        if not is_video(video_path):
            ext = os.path.splitext(video_path)[1].lower()
            raise InputValidationError(
                f'Unsupported video format: {ext or "(none)"}. '
                f'Supported video formats: {sorted(FRAME_EXTRACTION_VIDEO_EXTENSIONS)}'
            )

    def _validate_interval(self, interval: Any) -> float:
        """Validate and normalize the extraction interval."""
        try:
            interval = float(interval)
        except (TypeError, ValueError):
            raise InputValidationError(f'Invalid interval: {interval}. Must be a number.')

        if interval <= 0:
            raise InputValidationError('Interval must be positive (> 0).')
        if interval < MIN_INTERVAL:
            raise InputValidationError(
                f'Interval must be at least {MIN_INTERVAL} second(s). '
                f'Requested: {interval}s'
            )
        return interval

    def _get_video_metadata(self, video_path: str) -> dict[str, Any]:
        """Extract video metadata using ffprobe."""
        cmd = [
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height,r_frame_rate,duration,nb_frames",
            "-of", "json",
            video_path
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
            data = json.loads(result.stdout)
            if not data.get("streams"):
                raise TranscriptionFailureError("No video stream found in file.")
            stream = data["streams"][0]
            width = stream.get("width")
            height = stream.get("height")
            # Parse frame rate (can be fraction like "30000/1001")
            fps = None
            r_frame_rate = stream.get("r_frame_rate", "")
            if "/" in r_frame_rate:
                num, den = r_frame_rate.split("/")
                try:
                    fps = float(num) / float(den)
                except (ValueError, ZeroDivisionError):
                    pass
            elif r_frame_rate:
                try:
                    fps = float(r_frame_rate)
                except ValueError:
                    pass
            duration = stream.get("duration")
            if duration:
                duration = float(duration)
            nb_frames = stream.get("nb_frames")
            if nb_frames:
                nb_frames = int(nb_frames)
            return {
                "width": width,
                "height": height,
                "fps": fps,
                "duration": duration,
                "frame_count": nb_frames,
            }
        except subprocess.TimeoutExpired:
            raise TranscriptionFailureError("ffprobe timed out while reading video metadata.")
        except subprocess.CalledProcessError as e:
            raise TranscriptionFailureError(f"ffprobe failed: {e.stderr}")
        except json.JSONDecodeError:
            raise TranscriptionFailureError("Failed to parse ffprobe output.")
        except FileNotFoundError:
            raise TranscriptionFailureError("ffprobe not found. Ensure FFmpeg is installed and in PATH.")

    def _create_output_directory(self, base_name: str) -> Path:
        """Create a unique, safe output directory for this extraction."""
        safe_base = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", base_name)
        safe_base = re.sub(r"\s+", "_", safe_base)[:100]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        out_dir = self.output_base_dir / f"{safe_base}_{timestamp}"
        out_dir.mkdir(parents=True, exist_ok=True)
        return out_dir

    def _format_timestamp(self, seconds: float) -> str:
        """Format seconds as HH-MM-SS for filename."""
        if seconds < 0:
            seconds = 0
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}-{minutes:02d}-{secs:02d}"

    def extract_frames(
        self,
        video_path: str,
        interval: float = DEFAULT_INTERVAL,
        output_dir: Optional[str] = None,
    ) -> FrameExtractionResult:
        """Extract frames from a video at the specified interval.

        Args:
            video_path: Absolute path to the video file.
            interval: Extraction interval in seconds (default 5s).
            output_dir: Optional custom output directory.

        Returns:
            FrameExtractionResult with metadata and list of extracted frames.

        Raises:
            InputValidationError: For invalid input or interval.
            TranscriptionFailureError: For extraction failures.
        """
        # Validate inputs
        self._validate_video_file(video_path)
        interval = self._validate_interval(interval)

        # Get video metadata
        meta = self._get_video_metadata(video_path)
        width = meta.get("width")
        height = meta.get("height")
        fps = meta.get("fps")
        duration = meta.get("duration")
        frame_count = meta.get("frame_count")

        logger.info(
            "Video metadata: %dx%d, %.2f fps, %.2fs duration, %s frames",
            width or 0, height or 0, fps or 0, duration or 0, frame_count or "unknown"
        )

        # Determine output directory
        if output_dir:
            out_dir = Path(output_dir)
            out_dir.mkdir(parents=True, exist_ok=True)
        else:
            base_name = os.path.splitext(os.path.basename(video_path))[0]
            out_dir = self._create_output_directory(base_name)

        # Build FFmpeg command for frame extraction at regular intervals
        # Use fps filter: fps=1/interval to get one frame every 'interval' seconds
        # Start at t=0, then every interval seconds
        # Use simple numbering; we'll rename with timestamps afterward
        cmd = [
            "ffmpeg", "-y",  # overwrite output
            "-i", video_path,
            "-vf", f"fps=1/{interval}",
            "-q:v", "2",  # high quality JPG (2-31, lower is better)
            str(out_dir / "frame_%04d.jpg"),
        ]

        logger.info("Running FFmpeg: %s", " ".join(cmd))

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=max(300, int((duration or 60) * 2)),  # generous timeout
            )
        except subprocess.TimeoutExpired:
            raise TranscriptionFailureError(f"FFmpeg extraction timed out for {video_path}.")
        except FileNotFoundError:
            raise TranscriptionFailureError("FFmpeg not found. Ensure FFmpeg is installed and in PATH.")

        if result.returncode != 0:
            logger.error("FFmpeg stderr: %s", result.stderr)
            raise TranscriptionFailureError(
                f"FFmpeg extraction failed: {result.stderr[-500:]}"
            )

        # Collect extracted frames and rename with proper timestamps
        frames = []
        frame_files = sorted(out_dir.glob("frame_*.jpg"))
        for idx, frame_file in enumerate(frame_files, 1):
            # Calculate actual timestamp based on interval
            # idx=1 corresponds to t=0, idx=2 to t=interval, etc.
            timestamp = (idx - 1) * interval
            timestamp_str = self._format_timestamp(timestamp)

            # Rename file to include timestamp
            new_filename = f"frame_{idx:04d}_{self._format_timestamp(timestamp)}.jpg"
            new_path = out_dir / new_filename
            frame_file.rename(new_path)

            frames.append(FrameRecord(
                frame_number=idx,
                timestamp=(idx - 1) * interval,
                filename=new_filename,
                full_path=str(new_path),
                width=width,
                height=height,
            ))

        if not frames:
            raise TranscriptionFailureError(
                "No frames were extracted. The video may be shorter than the interval "
                "or contain no keyframes at the requested interval."
            )

        logger.info("Extracted %d frames to %s", len(frames), out_dir)

        return FrameExtractionResult(
            input_filename=os.path.basename(video_path),
            output_directory=str(out_dir),
            interval=interval,
            video_width=width,
            video_height=height,
            fps=fps,
            duration=duration,
            frame_count=frame_count or 0,
            extracted_frames=len(frames),
            frames=frames,
        )


def extract_frames(
    video_path: str,
    interval: float = DEFAULT_INTERVAL,
    output_dir: Optional[str] = None,
    output_base_dir: str = "outputs/extracted_frames",
) -> FrameExtractionResult:
    """Convenience function for frame extraction."""
    extractor = FrameExtractor(output_base_dir)
    return extractor.extract_frames(video_path, interval, output_dir)