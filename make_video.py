#!/usr/bin/env python3
"""
Reddit -> TTS -> 9:16 video with synced captions, fast FFmpeg + NVENC

Key points:
- TTS and SRT are produced from the same segments so timings match
- Segment durations are measured with ffprobe, not guessed
- Chunks are split by real duration to ~2 minutes per part
- Captions use libass with predictable pixel sizing via original_size
"""

import os
import re
import tempfile
import subprocess
import shlex
from pathlib import Path

import praw
import srt
from dotenv import load_dotenv
from google.cloud import texttospeech

# ---------------- Config ----------------

load_dotenv()

# Output framing
WIDTH  = int(os.getenv("WIDTH", "1080"))
HEIGHT = int(os.getenv("HEIGHT", "1920"))
FPS    = int(os.getenv("FPS", "30"))

# NVENC settings
NVENC_PRESET = os.getenv("NVENC_PRESET", "p6")
NVENC_CQ     = os.getenv("NVENC_CQ", "23")
FORCE_SOFTWARE = os.getenv("FORCE_SOFTWARE", "false").lower() == "true"

# Limits
MAX_CHUNK_SEC   = int(os.getenv("MAX_VIDEO_SECONDS", "120"))  # target part length
START_SEC       = float(os.getenv("START_SEC", "15"))         # start into content.mp4

# Caption style
CAPTION_SCALE       = float(os.getenv("CAPTION_SCALE", "0.035"))  # fraction of HEIGHT
CAPTION_OUTLINE     = int(os.getenv("CAPTION_OUTLINE", "5"))
CAPTION_ALIGN       = os.getenv("CAPTION_ALIGN", "2")             # 2 bottom center, 5 middle center
CAPTION_MARGIN_V    = int(os.getenv("CAPTION_MARGIN_V", "140"))
CAPTION_MARGIN_LR   = int(os.getenv("CAPTION_MARGIN_LR", "80"))
CAPTION_FONT        = os.getenv("CAPTION_FONT", "Arial")
CAPTION_PRIMARY     = os.getenv("CAPTION_PRIMARY", "&H0000FFFF&")   # yellow
CAPTION_OUTLINE_COL = os.getenv("CAPTION_OUTLINE_COLOR", "&H00000000&")  # black

# ---------------- Utils ----------------

def run(cmd: list[str]) -> subprocess.CompletedProcess:
    print("[ffmpeg]", " ".join(shlex.quote(a) for a in cmd))
    return subprocess.run(cmd, capture_output=True, text=True)

def ffprobe_duration(path: str) -> float:
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "quiet", "-show_entries", "format=duration", "-of", "csv=p=0", path],
            capture_output=True, text=True, check=True
        )
        return float(r.stdout.strip())
    except Exception:
        return 0.0

def safe_filename(text: str, maxlen=120) -> str:
    text = re.sub(r"[^a-zA-Z0-9 _()-]+", "", text).strip()
    if len(text) > maxlen:
        # Try to keep the part number by truncating from the middle
        if " (Part " in text:
            # Find the part number and keep it
            part_match = re.search(r" \(Part \d+\)$", text)
            if part_match:
                part_suffix = part_match.group(0)
                max_title_len = maxlen - len(part_suffix)
                title_part = text[:max_title_len].rsplit(" ", 1)[0]
                text = title_part + part_suffix
        else:
            text = text[:maxlen].rsplit(" ", 1)[0]
    return text or "output"

def split_into_sentences(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [p.strip() for p in parts if p.strip()]

def split_long_sentences(sentences: list[str], max_words_per_segment: int = 15) -> list[str]:
    """
    Break down long sentences into smaller segments for better caption display.
    Ensures each segment fits comfortably on screen while maintaining readability.
    """
    segments = []
    for sentence in sentences:
        words = sentence.split()
        if len(words) <= max_words_per_segment:
            segments.append(sentence)
        else:
            # Split long sentence into chunks
            for i in range(0, len(words), max_words_per_segment):
                chunk = " ".join(words[i:i + max_words_per_segment])
                if chunk.strip():
                    segments.append(chunk.strip())
    return segments

# ---------------- Reddit ----------------

def get_story(env):
    reddit = praw.Reddit(
        client_id=env["REDDIT_CLIENT_ID"],
        client_secret=env["REDDIT_CLIENT_SECRET"],
        user_agent=env["REDDIT_USER_AGENT"],
    )
    sub = env.get("SUBREDDIT", "nosleep")
    min_words = int(env.get("MIN_WORDS", "500"))
    max_words = int(env.get("MAX_WORDS", "1500"))

    print(f"Searching r/{sub} for posts with {min_words}-{max_words} words...")
    checked = 0
    for post in reddit.subreddit(sub).hot(limit=100):
        checked += 1
        if post.stickied or post.over_18:
            print(f"Post {checked}: skip stickied or NSFW")
            continue
        body = (post.selftext or "").strip()
        if not body:
            print(f"Post {checked}: skip no text")
            continue

        # prune edits and links
        body = re.sub(r"EDIT:.*", "", body, flags=re.IGNORECASE | re.DOTALL)
        body = re.sub(r"http[s]?://\S+", "", body)

        wc = len(re.findall(r"\b\w+\b", body))
        print(f"Post {checked}: {wc} words - {post.title[:60]}{'...' if len(post.title) > 60 else ''}")
        if wc < min_words:
            print("  too short")
            continue
        if wc > max_words:
            print("  too long")
            continue

        print("  Found")
        return {
            "title": post.title.strip(),
            "body": body,
            "permalink": f"https://reddit.com{post.permalink}",
            "id": post.id,
        }
    raise RuntimeError(f"No suitable posts found after checking {checked} posts")

# ---------------- TTS + SRT in one pass ----------------

def synthesize_segments(sentences: list[str]) -> tuple[list[dict], str]:
    """
    Create one wav per sentence, measure exact durations, return:
      - segments: [{path, text, dur}, ...]
      - temp_dir path to keep files alive until caller cleans up
    """
    creds = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "google-credentials.json")
    if Path(creds).exists():
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = creds

    client = texttospeech.TextToSpeechClient()
    voice_name = os.getenv("VOICE", "en-US-Neural2-C")
    voice = texttospeech.VoiceSelectionParams(language_code="en-US", name=voice_name)
    audio_config = texttospeech.AudioConfig(
        audio_encoding=texttospeech.AudioEncoding.LINEAR16,
        sample_rate_hertz=22050
    )
    print(f"Voice: {voice_name}")

    td = tempfile.mkdtemp()
    tdir = Path(td)
    segments = []
    for i, s in enumerate(sentences, 1):
        print(f"   TTS {i}/{len(sentences)}: {s[:70]!r}")
        resp = client.synthesize_speech(
            input=texttospeech.SynthesisInput(text=s[:4500]),
            voice=voice,
            audio_config=audio_config
        )
        wav = tdir / f"seg_{i:04d}.wav"
        wav.write_bytes(resp.audio_content)
        dur = ffprobe_duration(str(wav))
        if dur <= 0:
            # crude fallback to avoid zeros
            dur = max(0.8, 0.18 * max(1, len(s.split())))
        segments.append({"path": str(wav), "text": s, "dur": dur})
    return segments, td

def concat_wavs(wavs: list[str], out_path: str) -> bool:
    listfile = Path(out_path).with_suffix(".concat.txt")
    with open(listfile, "w", encoding="utf-8") as f:
        for p in wavs:
            f.write(f"file '{p}'\n")
    r = run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listfile), "-c", "copy", out_path])
    ok = r.returncode == 0
    if not ok:
        print(r.stderr)
    return ok

def segments_to_chunks(segments: list[dict], max_len: float) -> list[list[dict]]:
    chunks, cur, t = [], [], 0.0
    for seg in segments:
        if t + seg["dur"] > max_len and cur:
            chunks.append(cur)
            cur, t = [], 0.0
        cur.append(seg)
        t += seg["dur"]
    if cur:
        chunks.append(cur)
    return chunks

def srt_from_segment_chunk(chunk: list[dict]) -> str:
    entries = []
    t = 0.0
    for i, seg in enumerate(chunk, 1):
        start = srt.timedelta(seconds=t)
        end = srt.timedelta(seconds=t + seg["dur"])
        entries.append(srt.Subtitle(index=i, start=start, end=end, content=seg["text"]))
        t += seg["dur"]
    return srt.compose(entries)

# ---------------- FFmpeg render ----------------

def build_subs_vf(srt_path: str) -> str:
    """
    Predictable caption sizing:
      - original_size locks ASS to our canvas, so Fontsize works in pixels
      - WrapStyle=0 for smart word wrapping
    """
    # Use just the filename since we're copying to current directory
    srt_name = Path(srt_path).name
    fontsize = max(18, int(HEIGHT * CAPTION_SCALE))

    force_style = (
        f"Fontname={CAPTION_FONT},"
        f"Fontsize={fontsize},"
        f"Bold=1,"
        f"Outline={CAPTION_OUTLINE},"
        f"Shadow=0,"
        f"BorderStyle=1,"
        f"Alignment={CAPTION_ALIGN},"
        f"MarginV={CAPTION_MARGIN_V},"
        f"MarginL={CAPTION_MARGIN_LR},MarginR={CAPTION_MARGIN_LR},"
        f"WrapStyle=0,LineSpacing=4,"   # smart word wrapping
        f"PrimaryColour={CAPTION_PRIMARY},"
        f"OutlineColour={CAPTION_OUTLINE_COL}"
    )

    return (
        f"fps={FPS},"
        f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
        f"crop={WIDTH}:{HEIGHT},"
        f"subtitles={srt_name}:original_size={WIDTH}x{HEIGHT}:force_style='{force_style}'"
    )

def render_part(content_video: str, audio_path: str, srt_path: str, out_path: str, start_sec: float):
    vf = build_subs_vf(srt_path)
    
    if FORCE_SOFTWARE:
        # Force software encoding
        print("Using software encoding (FORCE_SOFTWARE=true)")
        args = [
            "ffmpeg", "-y",
            "-ss", str(start_sec), "-i", content_video,
            "-i", audio_path,
            "-vf", vf,
            "-map", "0:v", "-map", "1:a",
            "-c:v", "libx264", "-preset", "medium", "-crf", "23",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart",
            "-shortest",
            out_path,
        ]
    else:
        # Try NVENC first, fallback to software encoding if not available
        print("Trying NVENC encoding...")
        args = [
            "ffmpeg", "-y",
            "-ss", str(start_sec), "-i", content_video,
            "-i", audio_path,
            "-vf", vf,
            "-map", "0:v", "-map", "1:a",
            "-c:v", "h264_nvenc", "-preset", NVENC_PRESET, "-cq", NVENC_CQ,
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart",
            "-shortest",
            out_path,
        ]
        
        r = run(args)
        if r.returncode != 0:
            print("NVENC failed, trying software encoding...")
            # Fallback to software encoding
            args = [
                "ffmpeg", "-y",
                "-ss", str(start_sec), "-i", content_video,
                "-i", audio_path,
                "-vf", vf,
                "-map", "0:v", "-map", "1:a",
                "-c:v", "libx264", "-preset", "medium", "-crf", "23",
                "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "128k",
                "-movflags", "+faststart",
                "-shortest",
                out_path,
            ]
            r = run(args)
            if r.returncode != 0:
                print(r.stderr)
                return None
        else:
            return out_path
    
    # Run the final command
    r = run(args)
    if r.returncode != 0:
        print(r.stderr)
        return None
    
    return out_path

# ---------------- Main ----------------

def main():
    env = {
        "REDDIT_CLIENT_ID": os.getenv("REDDIT_CLIENT_ID", ""),
        "REDDIT_CLIENT_SECRET": os.getenv("REDDIT_CLIENT_SECRET", ""),
        "REDDIT_USER_AGENT": os.getenv("REDDIT_USER_AGENT", "reddit-video-bot/1.0"),
        "SUBREDDIT": os.getenv("SUBREDDIT", "stories"),
        "MIN_WORDS": os.getenv("MIN_WORDS", "500"),
        "MAX_WORDS": os.getenv("MAX_WORDS", "1500"),
        "VOICE": os.getenv("VOICE", "en-US-Neural2-C"),
        "CONTENT_VIDEO": os.getenv("CONTENT_VIDEO", "content.mp4"),
        "OUT_DIR": os.getenv("OUT_DIR", "outputs"),
    }

    out_dir = Path(env["OUT_DIR"]); out_dir.mkdir(exist_ok=True)

    print("Reddit TikTok Video Generator")
    print("=" * 40)
    try:
        print("Fetching Reddit post...")
        story = get_story(env)
        print(f"Found: {story['title']}")
        print(f"Link: {story['permalink']}")

        # Build sentences list
        sentences = [story["title"]] + split_into_sentences(story["body"])
        print(f"Original sentences: {len(sentences)}")
        
        # Break down long sentences for better caption display
        caption_segments = split_long_sentences(sentences, max_words_per_segment=15)
        print(f"Segments after splitting: {len(caption_segments)}")

        # TTS one file per segment, measure durations
        segments, temp_dir = synthesize_segments(caption_segments)

        # Split into real-time chunks
        chunks = segments_to_chunks(segments, MAX_CHUNK_SEC)
        print(f"Parts: {len(chunks)} (~{MAX_CHUNK_SEC}s each)")

        made = []
        for idx, chunk in enumerate(chunks, 1):
            part_title = f"{story['title']} (Part {idx})" if len(chunks) > 1 else story['title']
            safe = safe_filename(part_title)

            # Build SRT from exact segment durations
            srt_text = srt_from_segment_chunk(chunk)
            srt_path = str(Path(temp_dir) / f"part_{idx:02d}.srt")
            Path(srt_path).write_text(srt_text, encoding="utf-8")
            
            # Also copy to current directory for FFmpeg compatibility
            local_srt_path = f"part_{idx:02d}.srt"
            Path(local_srt_path).write_text(srt_text, encoding="utf-8")

            # Concat the chunk audio
            audio_path = str(Path(temp_dir) / f"part_{idx:02d}.wav")
            if not concat_wavs([seg["path"] for seg in chunk], audio_path):
                print(f"Audio concat failed for part {idx}")
                continue

            # Render this part
            out_path = str(out_dir / f"{safe}.mp4")
            print("Rendering part", idx)
            out = render_part(env["CONTENT_VIDEO"], audio_path, srt_path, out_path, start_sec=START_SEC)
            if out:
                print("Wrote", out)
                made.append(out)
                
                # Clean up local SRT file after successful render
                try:
                    Path(local_srt_path).unlink()
                    print(f"   Cleaned up {local_srt_path}")
                except Exception as e:
                    print(f"   Could not clean up {local_srt_path}: {e}")
            else:
                print(f"FFmpeg failed for part {idx}")
                
                # Clean up local SRT file even if render failed
                try:
                    Path(local_srt_path).unlink()
                    print(f"   Cleaned up {local_srt_path} (render failed)")
                except Exception as e:
                    print(f"   Could not clean up {local_srt_path}: {e}")

        if made:
            print("Done")
            for p in made:
                print("   ", p)
        else:
            print("No videos produced")

    except Exception as e:
        print("Fatal error:", e)
        import traceback; traceback.print_exc()

if __name__ == "__main__":
    main()
