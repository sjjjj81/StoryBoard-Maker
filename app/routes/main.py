"""Main UI routes for the Local Video Transcriber application."""

from flask import Blueprint, render_template, request, current_app
from app.workers import get_job_registry
from app.workers.models import JobType, JobStatus

bp = Blueprint('main', __name__)


@bp.route('/')
def index():
    """Dashboard / landing page."""
    from app.workers.registry import get_job_registry
    registry = get_job_registry()
    jobs = registry.list_jobs()
    recent_jobs = jobs[:10]  # Show latest 10 jobs
    return render_template('index.html', recent_jobs=recent_jobs)


@bp.route('/transcribe')
def transcribe():
    """Transcription page."""
    return render_template('transcribe.html')


@bp.route('/extract')
def extract():
    """Frame extraction page."""
    return render_template('extract.html')


@bp.route('/jobs')
def jobs():
    """Recent jobs page."""
    return render_template('jobs.html')