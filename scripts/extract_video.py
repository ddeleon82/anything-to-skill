"""Video extraction — transcripts, frame sampling, metadata."""
import json
import os
import re
import subprocess
import tempfile
from dataclasses import dataclass, field
from typing import Optional

try:
    from youtube_transcript_api import YouTubeTranscriptApi
except ImportError:
    YouTubeTranscriptApi = None


@dataclass
class TranscriptResult:
    text: str
    segments: list
    method: str  # "youtube_transcript_api", "yt-dlp", "whisper"


@dataclass
class FrameResult:
    frames: list  # List of {"path": str, "timestamp": float}
    threshold: float
    count: int


@dataclass
class VideoExtraction:
    url: str
    transcript: Optional[TranscriptResult]
    frames: Optional[FrameResult]
    metadata: dict
    diagnostic: dict


def extract_video_id(url: str) -> Optional[str]:
    """Extract YouTube video ID from URL."""
    patterns = [
        r"(?:v=|/v/|youtu\.be/)([a-zA-Z0-9_-]{11})",
        r"(?:shorts/)([a-zA-Z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def extract_subtitles_api(video_id: str) -> Optional[TranscriptResult]:
    """Try youtube_transcript_api first (fastest, no download needed)."""
    try:
        segments = YouTubeTranscriptApi.get_transcript(video_id)
        text = "\n".join(seg["text"] for seg in segments)
        return TranscriptResult(text=text, segments=segments, method="youtube_transcript_api")
    except Exception:
        return None


def parse_vtt_file(vtt_path: str) -> Optional[TranscriptResult]:
    """Parse a VTT subtitle file into text and segments."""
    if not os.path.exists(vtt_path):
        return None
    try:
        with open(vtt_path, "r", encoding="utf-8") as f:
            content = f.read()

        lines = []
        seen = set()
        for line in content.split("\n"):
            line = line.strip()
            if not line or line.startswith("WEBVTT") or "-->" in line or line.isdigit():
                continue
            clean = re.sub(r"<[^>]+>", "", line)
            if clean and clean not in seen:
                lines.append(clean)
                seen.add(clean)

        text = "\n".join(lines)
        segments = [{"text": line, "start": 0.0} for line in lines]
        return TranscriptResult(text=text, segments=segments, method="yt-dlp")
    except Exception:
        return None


def extract_subtitles_yt_dlp(url: str) -> Optional[TranscriptResult]:
    """Fallback: use yt-dlp to download subtitle track."""
    with tempfile.TemporaryDirectory() as tmpdir:
        output_template = os.path.join(tmpdir, "subs")
        try:
            subprocess.run(
                [
                    "yt-dlp",
                    "--write-subs",
                    "--write-auto-subs",
                    "--sub-lang", "en",
                    "--skip-download",
                    "--sub-format", "vtt",
                    "-o", output_template,
                    url,
                ],
                capture_output=True,
                timeout=60,
            )
            # Try the expected output path directly (yt-dlp naming convention)
            expected_path = output_template + ".en.vtt"
            result = parse_vtt_file(expected_path)
            if result:
                return result
            # Fallback: scan directory for any .vtt file
            for f in os.listdir(tmpdir):
                if f.endswith(".vtt"):
                    return parse_vtt_file(os.path.join(tmpdir, f))
        except Exception:
            pass
    return None


def extract_transcript(url: str) -> Optional[TranscriptResult]:
    """Extract transcript using fallback chain: API → yt-dlp → Whisper."""
    video_id = extract_video_id(url)

    # Try 1: youtube_transcript_api (fastest)
    if video_id:
        result = extract_subtitles_api(video_id)
        if result and len(result.text.split()) > 50:
            return result

    # Try 2: yt-dlp subtitle download
    result = extract_subtitles_yt_dlp(url)
    if result and len(result.text.split()) > 50:
        return result

    # Try 3: Whisper (slowest, requires audio download)
    return extract_transcript_whisper(url)


def extract_transcript_whisper(url: str) -> Optional[TranscriptResult]:
    """Last resort: download audio and transcribe with Whisper."""
    try:
        import whisper
    except ImportError:
        return None

    with tempfile.TemporaryDirectory() as tmpdir:
        audio_path = os.path.join(tmpdir, "audio.mp3")
        try:
            subprocess.run(
                ["yt-dlp", "-x", "--audio-format", "mp3", "-o", audio_path, url],
                capture_output=True,
                timeout=120,
            )
            if not os.path.exists(audio_path):
                return None

            model = whisper.load_model("base")
            result = model.transcribe(audio_path)
            segments = [
                {"text": seg["text"].strip(), "start": seg["start"]}
                for seg in result["segments"]
            ]
            text = "\n".join(seg["text"] for seg in segments)
            return TranscriptResult(text=text, segments=segments, method="whisper")
        except Exception:
            return None


def extract_metadata_yt_dlp(url: str) -> dict:
    """Extract video metadata using yt-dlp."""
    try:
        result = subprocess.run(
            ["yt-dlp", "--dump-json", "--no-download", url],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode == 0:
            data = json.loads(result.stdout)
            return {
                "title": data.get("title", ""),
                "author": data.get("uploader", ""),
                "publish_date": data.get("upload_date", ""),
                "duration": data.get("duration", 0),
                "description": data.get("description", "")[:500],
                "chapters": data.get("chapters", []),
            }
    except Exception:
        pass
    return {"title": "", "author": "", "publish_date": "", "duration": 0, "description": "", "chapters": []}
