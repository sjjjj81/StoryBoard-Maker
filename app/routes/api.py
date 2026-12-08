"""API routes for job management and file downloads."""

import os
from pathlib import Path
from flask import Blueprint, request, jsonify, send_file, current_app
from werkzeug.utils import secure_filename

from app.workers import get_job_registry, get_job_runner
from app.workers.models import JobType, JobStatus
from app.services.media_validation import validate_input_file, is_video, is_supported_media
from app.services.transcription_errors import InputValidationError, TranscriptionFailureError
from app.services.frame_extractor import extract_frames
from app.services.transcription_errors import TranscriptionFailureError

bp = Blueprint('api', __name__, url_prefix='/api')

# Configuration
MAX_CONTENT_LENGTH = 2 * 1024 * 1024 * 1024  # 2 GB
ALLOWED_TRANSCRIBE_FORMATS = {'txt', 'srt', 'docx', 'json'}
TEMP_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'temp')


def _get_temp_dir() -> Path:
    """Get the temp directory, creating it if needed."""
    temp_dir = Path(TEMP_DIR)
    temp_dir.mkdir(parents=True, exist_ok=True)
    return temp_dir


def _save_uploaded_file(file, job_id: str) -> str:
    """Save uploaded file to temp directory with safe name."""
    import uuid
    temp_dir = _get_temp_dir()
    original_filename = file.filename
    if not original_filename:
        raise ValueError("No filename provided")

    # Get safe extension
    ext = os.path.splitext(original_filename)[1].lower()
    safe_name = f"{job_id}{ext}"
    save_path = os.path.join(TEMP_DIR, safe_name)

    # Save file
    file.save(save_path)
    return save_path


def _validate_transcribe_request(files) -> tuple[str, str]:
    """Validate transcribe upload request."""
    if 'file' not in files:
        raise InputValidationError('No file uploaded')
    file = files['file']
    if not file.filename:
        raise InputValidationError('No file selected')

    # Validate media type
    try:
        validate_input_file(file.filename)
    except ValueError as e:
        raise InputValidationError(str(e))

    # Get model choice (optional)
    model = 'medium'  # default
    if 'model' in request.form:
        model = request.form['model']
        if model not in ('tiny', 'medium'):
            raise InputValidationError('Invalid model. Use "tiny" or "medium"')

    return file, model


def _validate_extract_request(files) -> tuple[str, float]:
    """Validate frame extraction upload request."""
    if 'file' not in files:
        raise InputValidationError('No file uploaded')
    file = files['file']
    if not file.filename:
        raise InputValidationError('No file selected')

    # Validate video format
    if not is_video(file.filename):
        ext = os.path.splitext(file.filename)[1].lower()
        raise InputValidationError(
            f'Unsupported video format: {ext or "(none)"}. '
            f'Supported: mp4, mkv, mov, avi, webm'
        )

    # Get interval (optional)
    interval = 5.0
    if 'interval' in request.form:
        try:
            interval = float(request.form['interval'])
            if interval < 1.0:
                raise ValueError
        except ValueError:
            raise InputValidationError('Interval must be a number >= 1.0')

    return file, interval


@bp.route('/transcribe/jobs', methods=['POST'])
def create_transcribe_job():
    """Create a transcription job."""
    try:
        file, model = _validate_transcribe_request(request.files)
    except InputValidationError as e:
        return jsonify({'error': str(e)}), 400

    # Create temp directory
    import uuid
    job_id = str(uuid.uuid4())
    temp_path = os.path.join(TEMP_DIR, f"{job_id}_{secure_filename(file.filename)}")
    os.makedirs(os.path.dirname(temp_path), exist_ok=True)

    # Save file
    file.save(temp_path)

    # Create job
    from app.workers import get_job_registry
    from app.workers.models import JobType
    from app.workers.runner import get_job_runner

    registry = get_job_registry()
    job_id = registry.create_job(
        job_type=JobType.TRANSCRIBE,
        input_filename=secure_filename(file.filename),
        temp_path=temp_path
    )

    # Store model choice in job metadata
    registry_obj = get_job_registry()
    job = registry_obj.get_job(job_id)
    if job:
        job.model = model  # Store model choice

    # Submit to runner
    runner = get_job_runner()
    if runner:
        runner.run_transcription_job(job)

    return jsonify({
        'job_id': job_id,
        'status': 'queued',
        'message': 'Transcription job queued'
    }), 202


@bp.route('/extract/jobs', methods=['POST'])
def create_extract_job():
    """Create a frame extraction job."""
    try:
        file, interval = _validate_extract_request(request.files)
    except InputValidationError as e:
        return jsonify({'error': str(e)}), 400

    # Create temp directory
    import uuid
    job_id = str(uuid.uuid4())
    temp_path = os.path.join(TEMP_DIR, f"{job_id}_{secure_filename(file.filename)}")
    os.makedirs(os.path.dirname(temp_path), exist_ok=True)

    # Save file
    file.save(temp_path)

    # Create job
    from app.workers import get_job_registry
    from app.workers.models import JobType
    from app.workers.runner import get_job_runner

    registry = get_job_registry()
    job_id = registry.create_job(
        job_type=JobType.EXTRACT,
        input_filename=secure_filename(file.filename),
        temp_path=temp_path
    )

    # Store interval in job metadata
    registry_obj = get_job_registry()
    job = registry_obj.get_job(job_id)
    if job:
        job.interval = interval

    # Submit to runner
    runner = get_job_runner()
    if runner:
        runner.run_extraction_job(job)

    return jsonify({
        'job_id': job_id,
        'status': 'queued',
        'message': 'Frame extraction job queued'
    }), 202


@bp.route('/jobs', methods=['GET'])
def list_jobs():
    """List jobs with pagination and filtering."""
    from app.workers.registry import get_job_registry
    from app.workers.models import JobStatus, JobType

    registry = get_job_registry()

    # Parse query parameters
    page = int(request.args.get('page', 1))
    limit = min(int(request.args.get('limit', 20)), 100)
    status_filter = request.args.get('status')
    type_filter = request.args.get('type')

    # Validate status filter
    if status_filter:
        try:
            status_filter = JobStatus(status_filter)
        except ValueError:
            return jsonify({'error': 'Invalid status filter'}), 400

    # Validate type filter
    if type_filter:
        try:
            type_filter = JobType(type_filter)
        except ValueError:
            return jsonify({'error': 'Invalid type filter'}), 400

    # Get all jobs and filter
    all_jobs = registry.list_jobs()
    if status_filter:
        all_jobs = [j for j in all_jobs if j.status == status_filter]
    if type_filter:
        all_jobs = [j for j in all_jobs if j.job_type == type_filter]

    # Pagination
    total = len(all_jobs)
    pages = (total + 19) // 20  # page size = 20
    start = (page - 1) * 20
    end = start + 20
    paginated_jobs = all_jobs[start:end]

    return jsonify({
        'jobs': [job.to_dict() for job in paginated_jobs],
        'pagination': {
            'page': page,
            'limit': 20,
            'total': total,
            'pages': pages
        }
    })


@bp.route('/jobs/<job_id>/status', methods=['GET'])
def get_job_status(job_id: str):
    """Get job status."""
    from app.workers.registry import get_job_registry

    registry = get_job_registry()
    job = registry.get_job(job_id)

    if not job:
        return jsonify({'error': 'Job not found'}), 404

    return jsonify(job.to_dict())


@bp.route('/download/transcribe/<job_id>/<format>', methods=['GET'])
def download_transcribe(job_id: str, format: str):
    """Download transcription export."""
    if format not in {'txt', 'srt', 'docx', 'json'}:
        return jsonify({'error': 'Invalid format'}), 400

    from app.workers.registry import get_job_registry
    registry = get_job_registry()
    job = registry.get_job(job_id)

    if not job:
        return jsonify({'error': 'Job not found'}), 404

    if job.status != 'completed':
        return jsonify({'error': 'Job not completed'}), 400

    if not job.result or 'exports' not in job.result:
        return jsonify({'error': 'No exports available'}), 404

    export_path = job.result['exports'].get(format)
    if not export_path or not os.path.exists(export_path):
        return jsonify({'error': 'Export file not found'}), 404

    # Verify path is within outputs directory
    try:
        export_path = Path(export_path).resolve()
        base_dir = Path('outputs/transcripts').resolve()
        export_path.relative_to(base_dir)
    except ValueError:
        return jsonify({'error': 'Invalid file path'}), 400

    return send_file(export_path, as_attachment=True)


@bp.route('/download/extract/<job_id>/<filename>', methods=['GET'])
def download_extract(job_id: str, filename: str):
    """Download extracted frame."""
    from app.workers.registry import get_job_registry
    registry = get_job_registry()
    job = registry.get_job(job_id)

    if not job:
        return jsonify({'error': 'Job not found'}), 404

    if job.status != 'completed':
        return jsonify({'error': 'Job not completed'}), 400

    # Build safe path
    try:
        base_dir = Path(job.result.get('output_directory', '')).resolve() if job.result else None
        if not base_dir or not base_dir.exists():
            return jsonify({'error': 'Output directory not found'}), 404

        # Verify filename is safe
        safe_filename = secure_filename(filename)
        if safe_filename != filename:
            return jsonify({'error': 'Invalid filename'}), 400

        file_path = Path(job.result['output_directory']) / safe_filename
        file_path = file_path.resolve()
        file_path.relative_to(Path(job.result['output_directory']).resolve())
    except (ValueError, KeyError):
        return jsonify({'error': 'Invalid file path'}), 400

    if not file_path.exists():
        return jsonify({'error': 'File not found'}), 404

    return send_file(file_path, as_attachment=True)


@bp.route('/extract/gallery/<job_id>', methods=['GET'])
def get_extract_gallery(job_id: str):
    """Get frame gallery data for a completed extraction job."""
    from app.workers.registry import get_job_registry

    registry = get_job_registry()
    job = registry.get_job(job_id)

    if not job:
        return jsonify({'error': 'Job not found'}), 404

    if job.status != 'completed':
        return jsonify({'error': 'Job not completed'}), 400

    if not job.result or 'frames' not in job.result:
        return jsonify({'error': 'No frames available'}), 404

    return jsonify({
        'job_id': job_id,
        'interval': job.result.get('interval'),
        'video_width': job.result.get('video_width'),
        'video_height': job.result.get('video_height'),
        'fps': job.result.get('fps'),
        'duration': job.result.get('duration'),
        'extracted_frames': job.result.get('extracted_frames'),
        'frames': job.result.get('frames', []),
    })


@bp.route('/cleanup', methods=['POST'])
def run_cleanup():
    """Run cleanup of temporary files and old job results."""
    from app.workers.cleanup import run_all_cleanup

    try:
        summary = run_all_cleanup()
        return jsonify({
            'success': True,
            'message': 'Cleanup completed',
            'summary': summary
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@bp.route('/delete/transcribe/<job_id>', methods=['POST'])
def delete_transcribe_outputs(job_id: str):
    """Delete transcription outputs for a completed job."""
    from app.workers.registry import get_job_registry
    from app.services.export_service import ExportService
    import os
    from pathlib import Path

    registry = get_job_registry()
    job = registry.get_job(job_id)

    if not job:
        return jsonify({'error': 'Job not found'}), 404

    if job.job_type.value != 'transcribe':
        return jsonify({'error': 'Job is not a transcription job'}), 400

    if job.status != 'completed':
        return jsonify({'error': 'Can only delete outputs for completed jobs'}), 400

    if not job.result or 'exports' not in job.result:
        return jsonify({'error': 'No exports available to delete'}), 404

    export_service = ExportService()
    try:
        export_service.delete_exports(job.result.get('exports', {}))
        return jsonify({
            'success': True,
            'message': 'Transcription outputs deleted successfully'
        })
    except Exception as e:
        return jsonify({'error': f'Failed to delete outputs: {str(e)}'}), 500


@bp.route('/delete/extract/<job_id>', methods=['POST'])
def delete_extract_outputs(job_id: str):
    """Delete extracted frame outputs for a completed job."""
    from app.workers.registry import get_job_registry
    import os
    from pathlib import Path

    registry = get_job_registry()
    job = registry.get_job(job_id)

    if not job:
        return jsonify({'error': 'Job not found'}), 404

    if job.job_type != 'extract':
        return jsonify({'error': 'Job is not a frame extraction job'}), 400

    if job.status != 'completed':
        return jsonify({'error': 'Can only delete outputs for completed jobs'}), 400

    if not job.result or 'output_directory' not in job.result:
        return jsonify({'error': 'No extraction outputs available to delete'}), 404

    output_dir = Path(job.result.get('output_directory', ''))
    if not output_dir or not output_dir.exists():
        return jsonify({'error': 'Output directory not found'}), 404

    # Verify path is within allowed output directory
    try:
        output_dir.resolve().relative_to(Path('outputs/extracted_frames').resolve())
    except ValueError:
        return jsonify({'error': 'Invalid output directory path'}), 400

    try:
        import shutil
        shutil.rmtree(output_dir)
        return jsonify({
            'success': True,
            'message': 'Extracted frames deleted successfully'
        })
    except Exception as e:
        return jsonify({'error': f'Failed to delete frames: {str(e)}'}), 500