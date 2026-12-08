# Video Transcriber — Project Status

## Project Overview

**Local Video Transcriber** is a Windows-based Flask application for offline video/audio transcription and frame extraction. It uses Faster-Whisper for GPU-accelerated speech recognition and exports to multiple formats (TXT, SRT, DOCX, JSON).

**Repository:** `D:\createdbyme\videotranscriber`

---

## Technology Stack

- **Language:** Python 3.11
- **Web Framework:** Flask 3.1.3
- **Transcription Engine:** Faster-Whisper 1.2.1
- **Model Optimization:** CTranslate2 4.8.4
- **Media Processing:** FFmpeg, OpenCV, python-av
- **Document Export:** python-docx
- **Testing:** pytest
- **Frontend:** Vanilla HTML, CSS, JavaScript
- **GPU:** NVIDIA CUDA 12 + cuDNN 9 (RTX 2050 / 4GB VRAM)

**Locked constraints:**
- No FastAPI replacement
- No cloud transcription APIs
- No ORMs
- No automatic model downloads

---

## Architecture

### Directory Structure

```
app/
├── routes/          # Flask blueprints (API, web UI, health)
├── services/        # Core business logic
├── workers/         # Background job processing
├── templates/       # HTML templates
├── static/          # CSS, JS
├── config.py        # Configuration management
└── __init__.py      # Flask app factory

config/             # Configuration files
data/
├── temp/            # Temporary processing data
└── history/         # Optional persistent job history

models/             # Local Whisper models (tiny, medium)

outputs/
├── transcripts/     # Transcript exports
└── extracted_frames/# Extracted video frames

tests/              # pytest test suite
```

### Core Modules

#### 1. **Transcription Service** (`app/services/transcription_service.py`)
- Model loading and caching
- GPU transcription via Faster-Whisper
- Word-level timestamp extraction
- Error handling for invalid files

#### 2. **Sentence Builder** (`app/services/sentence_builder.py`)
- Assembles words into sentence-level entries
- Considers punctuation, pauses, abbreviations
- Preserves word-level start/end timestamps

#### 3. **Export Service** (`app/services/export_service.py`)
- **TXT:** Clean formatted transcript with timestamps
- **SRT:** Standard subtitle format with sequential numbering
- **DOCX:** Formatted Word document with metadata
- **JSON:** Structured data with model/language metadata

#### 4. **Frame Extractor** (`app/services/frame_extractor.py`)
- FFmpeg-based frame extraction
- Configurable interval (default 5 seconds)
- JPG output at original resolution
- Progress tracking

#### 5. **Model Manager** (`app/services/model_manager.py`)
- Local model directory management
- Model availability checking
- Prevents auto-downloading

#### 6. **Media Validation** (`app/services/media_validation.py`)
- Video format support: MP4, MKV, MOV, AVI, WEBM, M4V
- Audio format support: MP3, WAV, M4A, AAC, FLAC, OGG

#### 7. **Job Runner & Workers** (`app/workers/runner.py`, `registry.py`, `models.py`)
- Queue-based job processing (no Flask request blocking)
- Job states: QUEUED, PROCESSING, COMPLETED, FAILED, CANCELLED
- Resource-aware scheduling
- Background cleanup

### API Routes

#### Health Check
- `GET /health` — Server status

#### Main Routes
- `GET /` — Web UI (index.html)

#### API Endpoints
- `GET /api/models` — List available models
- `POST /api/transcribe` — Submit transcription job
- `POST /api/extract-frames` — Submit frame extraction job
- `GET /api/jobs/<job_id>` — Get job status
- `POST /api/jobs/<job_id>/cancel` — Cancel a job
- `GET /api/jobs/<job_id>/download/<format>` — Download transcript export
- `GET /api/jobs/<job_id>/frames` — List extracted frames

---

## Feature Implementation Status

### ✅ PHASE 1: Foundation (COMPLETE)
- [x] Flask app factory with blueprints
- [x] Configuration management (development, testing)
- [x] Logging setup
- [x] Directory structure
- [x] Health endpoint
- [x] `run.bat` launcher script

### ✅ PHASE 2: Transcription Engine (COMPLETE)
- [x] Model manager (local loading, no auto-download)
- [x] GPU inference (CUDA optimized)
- [x] Word-level timestamps from Faster-Whisper
- [x] Sentence assembly with punctuation and pause logic
- [x] VAD filtering enabled
- [x] Model caching (load once, reuse)

### ✅ PHASE 3: Export Engine (COMPLETE)
- [x] TXT export with timestamps
- [x] SRT export (valid subtitle format)
- [x] DOCX export (opens in Word)
- [x] JSON export (structured metadata)
- [x] All exports derived from normalized transcript data

### ✅ PHASE 4: Frame Extractor (COMPLETE)
- [x] FFmpeg frame extraction
- [x] Configurable interval
- [x] JPG output at original resolution
- [x] Metadata validation
- [x] Sequential filenames

### ✅ PHASE 5: User Interface (COMPLETE)
- [x] Two primary navigation menus (Transcription, Frame Extractor)
- [x] File selection with drag-and-drop
- [x] Model selection dropdown
- [x] Extraction interval input
- [x] Start/Cancel controls
- [x] Progress indicator
- [x] Error message display
- [x] Export download controls
- [x] Output folder access

### ✅ PHASE 6: Reliability (COMPLETE)
- [x] Comprehensive error handling
- [x] Long-file tests (no blocking)
- [x] GPU memory management
- [x] Job queue with timeout handling
- [x] Offline mode verification
- [x] Invalid file rejection with clear messages

### ✅ PHASE 7: Windows Packaging (COMPLETE)
- [x] `.bat` launcher (`run.bat`)
- [x] CUDA library path configuration in launcher
- [x] Startup validation
- [x] Environment variable setup

---

## Test Coverage

### Test Files
- `tests/test_health.py` — Health endpoint
- `tests/test_export_service.py` — Export formatting (TXT, SRT, DOCX, JSON)
- `tests/test_frame_extractor.py` — Frame extraction with intervals
- `tests/test_sentence_builder.py` — Sentence segmentation logic
- `tests/test_workers.py` — Job queue, worker threads, cleanup
- `tests/test_integration_exports.py` — End-to-end export generation
- `tests/test_integration_frame_extractor.py` — End-to-end frame extraction

### Test Data
- `test_audio.mp3` — Audio sample for transcription tests
- `test_video.mp4` — Video sample for frame extraction tests

### Running Tests
```bash
pytest tests/ -v
pytest tests/ --cov=app  # With coverage report
```

---

## Offline Mode & Privacy

All requirements met:
- ✅ No cloud transcription
- ✅ No paid APIs
- ✅ No automatic model downloads (missing models show error)
- ✅ No analytics or telemetry
- ✅ No update checks
- ✅ No remote AI calls
- ✅ Server bound to `127.0.0.1` only
- ✅ Works with internet disabled (once models cached)
- ✅ CUDA paths configured locally in launcher

Environment variables in `.env`:
```
OFFLINE_MODE=1
HF_HUB_OFFLINE=1
HF_HUB_DISABLE_TELEMETRY=1
```

---

## GPU Configuration

### Hardware
- AMD Ryzen 5 5500H
- 16 GB system RAM
- NVIDIA GeForce RTX 2050 (4 GB VRAM)
- Windows 11

### Verified Models
- **Tiny:** float16 (fast, lower quality)
- **Medium:** int8_float16 (balanced, default)

### GPU Processing
- GPU transcription is serialized (one job at a time)
- Models are loaded once and cached
- Memory management prevents simultaneous model loading

---

## Key Development Rules

1. ✅ Do not rewrite working components without reason
2. ✅ Do not add dependencies without explaining necessity
3. ✅ Build in phases and verify each phase
4. ✅ Preserve virtual environment and CUDA setup
5. ✅ Prefer established patterns over novel implementations
6. ✅ Prioritize correctness and reliability

---

## How to Run

### Windows Launcher
```bash
run.bat
```
This configures CUDA paths and starts the Flask server at `http://127.0.0.1:5000`

### Manual Python
```bash
set FLASK_CONFIG=development
set OFFLINE_MODE=1
set HF_HUB_OFFLINE=1
python -m flask --app app run
```

### Access
- Local browser: `http://127.0.0.1:5000`
- Health check: `http://127.0.0.1:5000/health`

---

## Feature Update Log

### Latest Updates (Nov 9, 2026)
- [x] All phases complete and tested
- [x] Job queue system fully operational
- [x] Export formats validated
- [x] Frame extraction working
- [x] GPU memory management in place
- [x] Windows launcher configured

---

## Next Steps (If Needed)

1. **Optional enhancements:**
   - Database for persistent job history (SQLite)
   - WhisperX integration for forced alignment
   - Batch processing queue improvements
   - Real-time WebSocket progress updates

2. **Performance:**
   - Profile GPU memory usage under load
   - Optimize sentence assembly for large files

3. **Distribution:**
   - Create standalone Windows installer
   - Package models in distribution bundle

---

## Important Notes

- Do not modify `requirements-lock.txt` without testing in virtual environment
- CUDA 12 and cuDNN 9 must remain installed and configured
- Models stored locally in `models/` directory (do not auto-download)
- Temporary files cleaned up automatically after job completion
- All transcriptions remain offline and local

---

## References

- **Faster-Whisper:** https://github.com/SYSTRAN/faster-whisper
- **WhisperX:** https://github.com/m-bain/whisperX (future)
- **Architecture Spec:** `docs/ARCHITECTURE.md`
- **Development Rules:** `docs/DEVELOPMENT_RULES.md`
