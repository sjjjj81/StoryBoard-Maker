@echo off
setlocal enabledelayedexpansion

:: Change to project root
pushd "%~dp0"

:: Check for virtual environment
if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found at .venv\Scripts\python.exe
    echo Please create the virtual environment first: python -m venv .venv
    pause
    exit /b 1
)

:: Set offline environment variables
set HF_HUB_OFFLINE=1
set HF_HUB_DISABLE_TELEMETRY=1
set OFFLINE_MODE=1

:: Set Flask application
set FLASK_APP=app:create_app

:: Set CUDA library path for this process only
set "CUDA_LIBS_PATH=%~dp0tools\cuda-libs"
set "PATH=%CUDA_LIBS_PATH%;%PATH%"

:: Set offline environment variables
set HF_HUB_OFFLINE=1
set HF_HUB_DISABLE_TELEMETRY=1
set OFFLINE_MODE=1

:: Set CUDA library path for this process only
set "CUDA_LIBS_PATH=%~dp0tools\cuda-libs"
set "PATH=%CUDA_LIBS_PATH%;%PATH%"

:: Start Flask application on localhost
echo Starting Local Video Transcriber...
echo Application will be available at http://127.0.0.1:5000
echo.

.venv\Scripts\python.exe -m flask run --host=127.0.0.1 --port=5000

echo.
echo Application stopped.
pause
