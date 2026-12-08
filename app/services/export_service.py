"""Export service for transcription results in multiple formats."""

import json
import os
import re
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from app.services.sentence_builder import Sentence
from app.services.transcription_errors import TranscriptionFailureError
from app.services.transcription_service import TranscriptionResult


SUPPORTED_FORMATS = {"txt", "srt", "docx", "json"}


def _sanitize_filename(filename: str) -> str:
    """Remove path traversal and unsafe characters from filename."""
    name = os.path.basename(filename)
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    name = re.sub(r"\s+", "_", name)
    return name[:200]


def _ensure_output_dir(output_dir: str) -> Path:
    """Create output directory if it doesn't exist."""
    path = Path(output_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _format_timestamp(seconds: float) -> str:
    """Format seconds as HH:MM:SS,mmm for SRT."""
    if seconds < 0:
        seconds = 0
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int(round((seconds - int(seconds)) * 1000))
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def _format_timestamp_readable(seconds: float) -> str:
    """Format seconds as HH:MM:SS for readable output."""
    if seconds < 0:
        seconds = 0
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


class ExportService:
    """Service for exporting transcription results to various formats."""

    def __init__(self, output_dir: str = "outputs/transcripts"):
        self.output_dir = _ensure_output_dir(output_dir)

    def _generate_filename(self, base_name: str, extension: str) -> Path:
        """Generate a unique output filename."""
        safe_base = _sanitize_filename(base_name)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]  # include milliseconds
        filename = f"{safe_base}_{timestamp}.{extension}"
        return self.output_dir / filename

    def export_txt(self, result: TranscriptionResult, sentences: list[Sentence],
                   filename: Optional[str] = None) -> Path:
        """Export as plain text with sentence timestamps."""
        if not sentences:
            raise TranscriptionFailureError("No sentences to export.")

        out_path = self._generate_filename(
            filename or result.filename or "transcript", "txt"
        )

        lines = []
        for s in sentences:
            # Skip empty or whitespace-only sentences
            if not s.text or not s.text.strip():
                continue
            ts = f"[{_format_timestamp_readable(s.start)} - {_format_timestamp_readable(s.end)}]"
            lines.append(f"{ts} {s.text.strip()}")

        if not lines:
            raise TranscriptionFailureError("No valid sentences to export.")

        out_path.write_text("\n".join(lines), encoding="utf-8")
        return out_path

    def export_srt(self, result: TranscriptionResult, sentences: list[Sentence],
                   filename: Optional[str] = None) -> Path:
        """Export as SubRip (SRT) subtitle format."""
        if not sentences:
            raise TranscriptionFailureError("No sentences to export.")

        out_path = self._generate_filename(
            filename or result.filename or "transcript", "srt"
        )

        # Filter out empty sentences
        valid_sentences = [s for s in sentences if s.text and s.text.strip()]
        if not valid_sentences:
            raise TranscriptionFailureError("No valid sentences to export.")

        srt_lines = []
        for idx, s in enumerate(valid_sentences, 1):
            # Validate timestamps
            start = s.start
            end = s.end
            if start < 0:
                start = 0
            if end <= start:
                end = start + 1.0

            start_str = _format_timestamp(start)
            end_str = _format_timestamp(end)

            srt_lines.append(str(idx))
            srt_lines.append(f"{start_str} --> {end_str}")
            srt_lines.append(s.text.strip())
            srt_lines.append("")  # blank line between entries

        out_path.write_text("\n".join(srt_lines), encoding="utf-8")
        return out_path

    def export_docx(self, result: TranscriptionResult, sentences: list[Sentence],
                    filename: Optional[str] = None) -> Path:
        """Export as DOCX document."""
        if not sentences:
            raise TranscriptionFailureError("No sentences to export.")

        out_path = self._generate_filename(
            filename or result.filename or "transcript", "docx"
        )

        try:
            from docx import Document
            from docx.shared import Pt, Inches
            from docx.enum.text import WD_ALIGN_PARAGRAPH
        except ImportError as exc:
            raise TranscriptionFailureError(
                "python-docx is required for DOCX export but not available."
            ) from exc

        doc = Document()

        # Title
        title = doc.add_heading("Transcript", level=1)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Metadata table
        table = doc.add_table(rows=4, cols=2)
        table.style = "Light Grid Accent 1"
        meta = [
            ("Source File", result.filename),
            ("Model", result.model),
            ("Language", result.language),
            ("Duration", f"{result.duration:.2f}s" if result.duration else "Unknown"),
        ]
        for i, (key, val) in enumerate(meta):
            table.rows[i].cells[0].text = key
            table.rows[i].cells[1].text = str(val)

        doc.add_paragraph()  # spacer

        # Transcript content
        for s in sentences:
            # Skip empty or whitespace-only sentences
            if not s.text or not s.text.strip():
                continue
            p = doc.add_paragraph()
            # Timestamp
            run_ts = p.add_run(f"[{_format_timestamp_readable(s.start)} - {_format_timestamp_readable(s.end)}] ")
            run_ts.font.size = Pt(9)
            run_ts.font.bold = True
            # Text
            run_text = p.add_run(s.text.strip())
            run_text.font.size = Pt(11)

        doc.save(out_path)
        return out_path

    def export_json(self, result: TranscriptionResult, sentences: list[Sentence],
                    filename: Optional[str] = None) -> Path:
        """Export as structured JSON with full metadata."""
        out_path = self._generate_filename(
            filename or result.filename or "transcript", "json"
        )

        # Convert sentences to dicts
        sentence_dicts = [s.to_dict() for s in sentences]

        # Ensure all words have probability key
        words_with_prob = []
        for w in result.words:
            word_copy = dict(w)
            if "probability" not in word_copy:
                word_copy["probability"] = None
            words_with_prob.append(word_copy)

        export_data = {
            "metadata": {
                "source_file": result.filename,
                "model": result.model,
                "language": result.language,
                "duration": result.duration,
                "generated_at": datetime.now().isoformat(),
                "sentence_count": len(sentence_dicts),
            },
            "segments": result.segments,
            "words": words_with_prob,
            "sentences": sentence_dicts,
        }

        out_path.write_text(
            json.dumps(export_data, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )
        return out_path

    def export_all(self, result: TranscriptionResult, sentences: list[Sentence],
                   formats: Optional[list[str]] = None,
                   filename: Optional[str] = None) -> dict[str, Path]:
        """Export to multiple formats at once."""
        if formats is None:
            formats = ["txt", "srt", "docx", "json"]

        exported = {}
        for fmt in formats:
            if fmt not in SUPPORTED_FORMATS:
                raise TranscriptionFailureError(f"Unsupported export format: {fmt}")

            if fmt == "txt":
                exported["txt"] = self.export_txt(result, sentences, filename)
            elif fmt == "srt":
                exported["srt"] = self.export_srt(result, sentences, filename)
            elif fmt == "docx":
                exported["docx"] = self.export_docx(result, sentences, filename)
            elif fmt == "json":
                exported["json"] = self.export_json(result, sentences, filename)

        return exported

    def delete_exports(self, exports: dict[str, Path]) -> None:
        """Delete all exported files."""
        for fmt, path in exports.items():
            if path and path.exists():
                path.unlink()
                logger.info("Deleted export: %s", path)