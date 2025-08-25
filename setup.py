#!/usr/bin/env python3
"""
Setup script for Reddit TikTok Automation
This script helps you create the .env file and verify prerequisites.
"""

import os
import sys
import subprocess
from pathlib import Path

def check_ffmpeg():
    """Check if FFmpeg and ffprobe are available."""
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        print("✓ FFmpeg found")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("✗ FFmpeg not found. Please install FFmpeg and add it to PATH.")
        return False
    
    try:
        subprocess.run(['ffprobe', '-version'], capture_output=True, check=True)
        print("✓ ffprobe found")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("✗ ffprobe not found. Please install FFmpeg and add it to PATH.")
        return False
    
    return True

def check_google_credentials():
    """Check if Google Cloud credentials are set."""
    creds = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
    if creds:
        if os.path.exists(creds):
            print(f"✓ Google Cloud credentials found: {creds}")
            return True
        else:
            print(f"✗ Google Cloud credentials file not found: {creds}")
            return False
    else:
        print("✗ GOOGLE_APPLICATION_CREDENTIALS environment variable not set")
        return False

def create_env_file():
    """Create .env file with user input."""
    print("\n=== Creating .env file ===")
    
    env_content = []
    
    # Reddit credentials
    print("\nReddit API Setup:")
    print("1. Go to https://www.reddit.com/prefs/apps")
    print("2. Create a new app (script type)")
    print("3. Note the client_id (string under app name) and client_secret")
    
    client_id = input("\nEnter your Reddit client_id: ").strip()
    client_secret = input("Enter your Reddit client_secret: ").strip()
    username = input("Enter your Reddit username: ").strip()
    
    env_content.extend([
        f"REDDIT_CLIENT_ID={client_id}",
        f"REDDIT_CLIENT_SECRET={client_secret}",
        f"REDDIT_USER_AGENT=reddit-video-bot/1.0 by {username}",
        ""
    ])
    
    # Content settings
    print("\nContent Settings (press Enter for defaults):")
    
    subreddit = input("Target subreddit [stories]: ").strip() or "stories"
    min_words = input("Minimum words per post [200]: ").strip() or "200"
    max_words = input("Maximum words per post [1000]: ").strip() or "1000"
    voice = input("TTS voice [en-US-Neural2-C]: ").strip() or "en-US-Neural2-C"
    
    env_content.extend([
        f"SUBREDDIT={subreddit}",
        f"MIN_WORDS={min_words}",
        f"MAX_WORDS={max_words}",
        f"VOICE={voice}",
        "AUDIO_RATE=22050",
        "CONTENT_VIDEO=content.mp4",
        "OUT_DIR=outputs",
        ""
    ])
    
    # Caption settings
    print("\nCaption Settings (press Enter for defaults):")
    
    caption_scale = input("Caption scale [0.035]: ").strip() or "0.035"
    caption_align = input("Caption alignment [2]: ").strip() or "2"
    caption_margin_v = input("Vertical margin [140]: ").strip() or "140"
    caption_margin_lr = input("Left/Right margin [80]: ").strip() or "80"
    caption_outline = input("Outline thickness [5]: ").strip() or "5"
    caption_font = input("Font [Arial]: ").strip() or "Arial"
    
    env_content.extend([
        f"CAPTION_SCALE={caption_scale}",
        f"CAPTION_ALIGN={caption_align}",
        f"CAPTION_MARGIN_V={caption_margin_v}",
        f"CAPTION_MARGIN_LR={caption_margin_lr}",
        f"CAPTION_OUTLINE={caption_outline}",
        f"CAPTION_FONT={caption_font}",
        ""
    ])
    
    # Encoding settings
    print("\nEncoding Settings:")
    force_software = input("Force software encoding? (y/N): ").strip().lower()
    force_software = "true" if force_software in ['y', 'yes'] else "false"
    
    env_content.extend([
        f"FORCE_SOFTWARE={force_software}",
        ""
    ])
    
    # Write .env file
    env_path = Path('.env')
    with open(env_path, 'w') as f:
        f.write('\n'.join(env_content))
    
    print(f"\n✓ Created .env file at {env_path.absolute()}")
    return True

def main():
    print("Reddit TikTok Automation Setup")
    print("=" * 40)
    
    # Check prerequisites
    print("\n=== Checking Prerequisites ===")
    ffmpeg_ok = check_ffmpeg()
    google_ok = check_google_credentials()
    
    if not ffmpeg_ok:
        print("\nPlease install FFmpeg first:")
        print("- Windows: Download from https://ffmpeg.org/download.html")
        print("- macOS: brew install ffmpeg")
        print("- Ubuntu/Debian: sudo apt install ffmpeg")
        return False
    
    if not google_ok:
        print("\nPlease set up Google Cloud credentials:")
        print("1. Create a Google Cloud project")
        print("2. Enable Text-to-Speech API")
        print("3. Create a service account and download JSON key")
        print("4. Set environment variable:")
        if os.name == 'nt':  # Windows
            print("   set GOOGLE_APPLICATION_CREDENTIALS=C:\\path\\to\\key.json")
        else:
            print("   export GOOGLE_APPLICATION_CREDENTIALS=/path/to/key.json")
        return False
    
    # Create .env file
    if not create_env_file():
        return False
    
    # Final instructions
    print("\n=== Setup Complete! ===")
    print("\nNext steps:")
    print("1. Place your background video as 'content.mp4' in the project root")
    print("2. Create virtual environment: python -m venv .venv")
    print("3. Activate virtual environment:")
    if os.name == 'nt':  # Windows
        print("   .venv\\Scripts\\activate")
    else:
        print("   source .venv/bin/activate")
    print("4. Install dependencies: pip install -r requirements.txt")
    print("5. Run: python make_video.py")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
