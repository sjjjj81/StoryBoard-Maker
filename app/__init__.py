import os
from flask import Flask
from app.config import config_by_name

def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get('FLASK_CONFIG', 'default')

    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    from app.routes.health import bp as health_bp
    from app.routes.api import bp as api_bp
    from app.routes.main import bp as main_bp
    app.register_blueprint(health_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(main_bp)

    # Initialize job runner
    from app.workers.runner import init_job_runner
    from app.services.model_manager import ModelManager
    model_manager = ModelManager(app.config['MODELS_DIR'])
    init_job_runner(model_manager)

    _setup_logging(app)
    _ensure_directories(app)

    return app

def _setup_logging(app):
    import logging
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    handler.setFormatter(formatter)
    app.logger.addHandler(handler)
    app.logger.setLevel(logging.INFO)

def _ensure_directories(app):
    dirs = [
        app.config['TEMP_DIR'],
        app.config['HISTORY_DIR'],
        app.config['TRANSCRIPTS_DIR'],
        app.config['FRAMES_DIR'],
    ]
    for directory in dirs:
        os.makedirs(directory, exist_ok=True)
