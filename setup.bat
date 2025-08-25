@echo off
echo Reddit TikTok Automation Setup
echo ================================
echo.

echo Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.7+ from https://python.org
    pause
    exit /b 1
)

echo Checking FFmpeg...
ffmpeg -version >nul 2>&1
if errorlevel 1 (
    echo ERROR: FFmpeg is not installed or not in PATH
    echo Please install FFmpeg from https://ffmpeg.org/download.html
    pause
    exit /b 1
)

echo Checking ffprobe...
ffprobe -version >nul 2>&1
if errorlevel 1 (
    echo ERROR: ffprobe is not installed or not in PATH
    echo Please install FFmpeg from https://ffmpeg.org/download.html
    pause
    exit /b 1
)

echo.
echo Prerequisites check passed!
echo.

echo Creating virtual environment...
python -m venv .venv
if errorlevel 1 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)

echo Activating virtual environment...
call .venv\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)

echo Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo ================================
echo Setup Complete!
echo ================================
echo.
echo Next steps:
echo 1. Set GOOGLE_APPLICATION_CREDENTIALS environment variable
echo 2. Create .env file with your Reddit API credentials
echo 3. Place your background video as 'content.mp4'
echo 4. Run: python make_video.py
echo.
echo For interactive setup, run: python setup.py
echo.
echo Features:
echo - Smart sentence splitting for better captions
echo - GPU acceleration with automatic fallback
echo - Automatic cleanup of temporary files
echo - Multi-part video generation
echo.
pause
