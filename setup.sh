#!/bin/bash

echo "Reddit TikTok Automation Setup"
echo "================================"
echo

# Check Python
echo "Checking Python..."
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed or not in PATH"
    echo "Please install Python 3.7+ from https://python.org"
    exit 1
fi

# Check FFmpeg
echo "Checking FFmpeg..."
if ! command -v ffmpeg &> /dev/null; then
    echo "ERROR: FFmpeg is not installed or not in PATH"
    echo "Please install FFmpeg:"
    echo "  macOS: brew install ffmpeg"
    echo "  Ubuntu/Debian: sudo apt install ffmpeg"
    echo "  Or download from https://ffmpeg.org/download.html"
    exit 1
fi

# Check ffprobe
echo "Checking ffprobe..."
if ! command -v ffprobe &> /dev/null; then
    echo "ERROR: ffprobe is not installed or not in PATH"
    echo "Please install FFmpeg:"
    echo "  macOS: brew install ffmpeg"
    echo "  Ubuntu/Debian: sudo apt install ffmpeg"
    echo "  Or download from https://ffmpeg.org/download.html"
    exit 1
fi

echo
echo "Prerequisites check passed!"
echo

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv .venv
if [ $? -ne 0 ]; then
    echo "ERROR: Failed to create virtual environment"
    exit 1
fi

# Activate virtual environment
echo "Activating virtual environment..."
source .venv/bin/activate
if [ $? -ne 0 ]; then
    echo "ERROR: Failed to activate virtual environment"
    exit 1
fi

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "ERROR: Failed to install dependencies"
    exit 1
fi

echo
echo "================================"
echo "Setup Complete!"
echo "================================"
echo
echo "Next steps:"
echo "1. Set GOOGLE_APPLICATION_CREDENTIALS environment variable:"
echo "   export GOOGLE_APPLICATION_CREDENTIALS=/path/to/your-service-account.json"
echo "2. Create .env file with your Reddit API credentials"
echo "3. Place your background video as 'content.mp4'"
echo "4. Run: python make_video.py"
echo
echo "For interactive setup, run: python setup.py"
echo
echo "Features:"
echo "- Smart sentence splitting for better captions"
echo "- GPU acceleration with automatic fallback"
echo "- Automatic cleanup of temporary files"
echo "- Multi-part video generation"
echo
