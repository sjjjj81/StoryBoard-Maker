from flask import Blueprint, jsonify

bp = Blueprint('health', __name__)

@bp.route('/health')
def health_check():
    return jsonify({
        'status': 'healthy',
        'application': 'Local Video Transcriber',
        'version': '0.1.0'
    }), 200
