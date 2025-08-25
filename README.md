# Reddit TikTok Automation

This project automatically converts Reddit posts into TikTok-style videos with text-to-speech narration and hardcoded captions. It intelligently splits long sentences for better readability and automatically cleans up temporary files.

## ✨ Features

- **Smart Content Processing**: Automatically breaks down long sentences into screen-friendly segments
- **Dual Encoding Support**: GPU acceleration with NVENC, automatic fallback to software encoding
- **Automatic Cleanup**: Removes temporary files after each render
- **Flexible Caption Styling**: Customizable fonts, sizes, positions, and colors
- **Multi-part Videos**: Automatically splits long stories into manageable parts

## Prerequisites

### 1. Install FFmpeg and ffprobe
- Download from [https://ffmpeg.org/download.html](https://ffmpeg.org/download.html)
- Make sure both `ffmpeg` and `ffprobe` are on your system PATH
- Test with: `ffmpeg -version` and `ffprobe -version`

### 2. Google Cloud Text-to-Speech Setup
- Create a Google Cloud project
- Enable the Text-to-Speech API
- Create a service account and download the JSON key file
- Set environment variable:
  ```bash
  # Windows
  set GOOGLE_APPLICATION_CREDENTIALS=C:\path\to\your-service-account.json
  
  # Linux/Mac
  export GOOGLE_APPLICATION_CREDENTIALS=/path/to/your-service-account.json
  ```

### 3. Reddit API Setup
- Go to [https://www.reddit.com/prefs/apps](https://www.reddit.com/prefs/apps)
- Create a new app (script type)
- Note down:
  - `client_id` (the string under your app name)
  - `client_secret`
  - Create a user agent like: `reddit-video-bot/1.0 by your_username`

## Configuration

Create a `.env` file in the project root with the following variables:

```env
# Reddit API
REDDIT_CLIENT_ID=your_reddit_client_id
REDDIT_CLIENT_SECRET=your_reddit_client_secret
REDDIT_USER_AGENT=reddit-video-bot/1.0 by your_username

# Content Settings
SUBREDDIT=stories
MIN_WORDS=200
MAX_WORDS=1000
VOICE=en-US-Neural2-C
AUDIO_RATE=22050
CONTENT_VIDEO=content.mp4
OUT_DIR=outputs

# Caption Settings
CAPTION_SCALE=0.035
CAPTION_ALIGN=2
CAPTION_MARGIN_V=140
CAPTION_MARGIN_LR=80
CAPTION_OUTLINE=5
CAPTION_FONT=Arial

# Encoding Settings
FORCE_SOFTWARE=false
```

### Configuration Options

- **SUBREDDIT**: Target subreddit (default: stories)
- **MIN_WORDS/MAX_WORDS**: Word count filter for posts
- **VOICE**: Google TTS voice (try: en-US-Neural2-E, en-GB-Neural2-C, en-US-Chirp3-HD-Enceladus)
- **CONTENT_VIDEO**: Background video file (default: content.mp4)
- **OUT_DIR**: Output directory (default: outputs)
- **CAPTION_SCALE**: Caption size as fraction of video height (default: 0.035)
- **CAPTION_ALIGN**: Caption position (2=bottom center, 5=middle center)
- **FORCE_SOFTWARE**: Skip GPU encoding and use software encoding (default: false)

## Installation

1. Create virtual environment:
   ```bash
   python -m venv .venv
   ```

2. Activate virtual environment:
   ```bash
   # Windows
   .venv\Scripts\activate
   
   # Linux/Mac
   source .venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Quick Setup

Run the interactive setup script:
```bash
python setup.py
```

This will guide you through creating the `.env` file and verifying prerequisites.

## Usage

1. Place your background video as `content.mp4` in the project root
2. Run the script:
   ```bash
   python make_video.py
   ```

3. Output files will be created in the `outputs/` directory:
   - `{title} (Part 1).mp4`, `{title} (Part 2).mp4`, etc.
   - Each part is approximately 2 minutes long

## How It Works

1. **Reddit Scraping**: Fetches posts from specified subreddit, filters by word count
2. **Smart Text Processing**: 
   - Splits story into sentences for natural TTS pacing
   - Breaks down long sentences into screen-friendly segments (max 15 words)
3. **Text-to-Speech**: Generates audio for each segment using Google Cloud TTS
4. **Video Assembly**: 
   - Concatenates audio segments
   - Burns hardcoded captions using FFmpeg
   - Uses GPU acceleration (NVENC) with automatic fallback to software encoding
   - Outputs final MP4 with customizable font, outline, and positioning

## Encoding Options

### GPU Acceleration (Default)
- **Encoder**: `h264_nvenc` (NVIDIA GPU)
- **Preset**: `p6` (high quality)
- **Quality**: `cq 23` (high quality)

### Software Encoding (Fallback)
- **Encoder**: `libx264` (CPU)
- **Preset**: `medium` (balanced)
- **Quality**: `crf 23` (high quality)

### Force Software Encoding
Set `FORCE_SOFTWARE=true` in your `.env` file to skip GPU encoding entirely.

## Troubleshooting

- **FFmpeg not found**: Ensure FFmpeg is installed and on PATH
- **Google Cloud auth error**: Check `GOOGLE_APPLICATION_CREDENTIALS` environment variable
- **Reddit API error**: Verify client_id, client_secret, and user_agent in .env
- **No suitable posts**: Adjust MIN_WORDS/MAX_WORDS or try different subreddits
- **NVENC errors**: Set `FORCE_SOFTWARE=true` to use CPU encoding
- **Caption overflow**: Adjust `CAPTION_SCALE` or `CAPTION_MARGIN_LR` values

## Customization

- **Different voices**: Change VOICE in .env to any Google Neural voice
- **Subreddits**: Modify SUBREDDIT to target different communities (e.g., stories, writingprompts, shortstories)
- **Caption styling**: Adjust caption settings in .env file
- **Video length**: Modify MAX_VIDEO_SECONDS in the script (default: 120 seconds per part)

## Requirements

- Python 3.7+
- FFmpeg with ffprobe
- Google Cloud account with Text-to-Speech API
- Reddit API credentials
- Background video file (content.mp4)
- Optional: NVIDIA GPU for hardware acceleration
