import os
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = False
    TESTING = False
    OFFLINE_MODE = os.environ.get('OFFLINE_MODE', '1') == '1'

    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    MODELS_DIR = os.path.join(PROJECT_ROOT, 'models')
    TEMP_DIR = os.path.join(PROJECT_ROOT, 'data', 'temp')
    HISTORY_DIR = os.path.join(PROJECT_ROOT, 'data', 'history')
    TRANSCRIPTS_DIR = os.path.join(PROJECT_ROOT, 'outputs', 'transcripts')
    FRAMES_DIR = os.path.join(PROJECT_ROOT, 'outputs', 'extracted_frames')

    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 2 * 1024 * 1024 * 1024))

    DEFAULT_MODEL = os.environ.get('DEFAULT_MODEL', 'medium')
    DEFAULT_COMPUTE_TYPE = os.environ.get('DEFAULT_COMPUTE_TYPE', 'int8_float16')
    DEFAULT_LANGUAGE = os.environ.get('DEFAULT_LANGUAGE', 'en')
    DEFAULT_BEAM_SIZE = int(os.environ.get('DEFAULT_BEAM_SIZE', '5'))
    DEFAULT_VAD_FILTER = os.environ.get('DEFAULT_VAD_FILTER', '1') == '1'
    DEFAULT_WORD_TIMESTAMPS = os.environ.get('DEFAULT_WORD_TIMESTAMPS', '1') == '1'

    DEFAULT_FRAME_INTERVAL = int(os.environ.get('DEFAULT_FRAME_INTERVAL', '5'))
    DEFAULT_FRAME_FORMAT = os.environ.get('DEFAULT_FRAME_FORMAT', 'jpg')

    SERVER_NAME = os.environ.get('SERVER_NAME', None)


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    DEBUG = False
    SECRET_KEY = 'test-secret-key'


class ProductionConfig(Config):
    DEBUG = False
    SECRET_KEY = os.environ.get('SECRET_KEY')


config_by_name = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig,
}
