import os, sys, threading, time, urllib.request
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
os.environ['PATH'] = r'D:\createdbyme\videotranscriber\tools\cuda-libs' + ';' + os.environ.get('PATH', '')
sys.path.insert(0, r'D:\createdbyme\videotranscriber')

from flask.cli import ScriptInfo
info = ScriptInfo(app_import_path='app:create_app')
print('ScriptInfo created')
app = info.load_app()
print('App loaded:', app)

# Set SERVER_NAME BEFORE any request processing
app.config['SERVER_NAME'] = '127.0.0.1:5000'

# Test with test client first
with app.test_client() as c:
    r = c.get('/')
    print('Test client GET /:', r.status_code)
    r = c.get('/transcribe')
    print('Transcribe:', r.status_code)

import threading, time, urllib.request
from werkzeug.serving import run_simple
import threading, time

def run_server():
    from werkzeug.serving import run_simple
    run_simple('127.0.0.1', 5000, app, use_reloader=False, use_debugger=False)

if __name__ == '__main__':
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()
    time.sleep(1)

    try:
        req = urllib.request.Request('http://127.0.0.1:5000/')
        req.add_header('Host', '127.0.0.1:5000')
        resp = urllib.request.urlopen(req)
        print('urllib GET /:', resp.status, len(resp.read()))

        req = urllib.request.Request('http://127.0.0.1:5000/transcribe')
        req.add_header('Host', '127.0.0.1:5000')
        resp = urllib.request.urlopen(req)
        print('Transcribe:', resp.status, len(resp.read()))
    except Exception as e:
        print('Error:', e)