"""Video extraction — transcripts, frame sampling, metadata."""
import glob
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


def extract_frames(
    url: str, output_dir: str, threshold: float = 0.3, max_frames: int = 40
) -> Optional[FrameResult]:
    """Extract key frames using ffmpeg scene detection."""
    # Download video first
    video_path = os.path.join(output_dir, "video.mp4")
    try:
        subprocess.run(
            ["yt-dlp", "-f", "worst[ext=mp4]", "-o", video_path, url],
            capture_output=True,
            timeout=120,
        )
    except Exception:
        return None

    # Scene detection pass
    frames = _run_scene_detection(video_path, output_dir, threshold)

    # If zero frames, retry with lower threshold
    if not frames and threshold > 0.1:
        frames = _run_scene_detection(video_path, output_dir, threshold / 2)
        threshold = threshold / 2

    if not frames:
        return None

    # Cap at max_frames (sample evenly if excess)
    if len(frames) > max_frames:
        step = len(frames) / max_frames
        frames = [frames[int(i * step)] for i in range(max_frames)]

    # Resize frames to 1024px wide
    for frame in frames:
        _resize_frame(frame["path"], 1024)

    timestamps = _get_frame_timestamps(frames)
    return FrameResult(frames=frames, threshold=threshold, count=len(frames))


def _run_scene_detection(video_path: str, output_dir: str, threshold: float) -> list:
    """Run ffmpeg scene detection and return frame file paths with timestamps."""
    frame_pattern = os.path.join(output_dir, "frame_%04d.jpg")
    try:
        subprocess.run(
            [
                "ffmpeg", "-i", video_path,
                "-vf", f"select='gt(scene,{threshold})',showinfo",
                "-vsync", "vfr",
                "-q:v", "2",
                frame_pattern,
            ],
            capture_output=True,
            timeout=120,
        )
    except Exception:
        return []

    frame_files = sorted(glob.glob(os.path.join(output_dir, "frame_*.jpg")))
    timestamps = _get_frame_timestamps(frame_files)
    return [{"path": f, "timestamp": t} for f, t in zip(frame_files, timestamps)]


def _get_frame_timestamps(frames) -> list:
    """Extract timestamps from frame filenames or metadata."""
    if isinstance(frames, list) and len(frames) > 0:
        if isinstance(frames[0], dict):
            return [f.get("timestamp", i * 10.0) for i, f in enumerate(frames)]
        return [i * 10.0 for i in range(len(frames))]
    return []


def _resize_frame(frame_path: str, max_width: int = 1024):
    """Resize a frame to max_width using ffmpeg."""
    tmp_path = frame_path + ".tmp.jpg"
    try:
        subprocess.run(
            [
                "ffmpeg", "-i", frame_path,
                "-vf", f"scale={max_width}:-1",
                "-q:v", "2",
                "-y", tmp_path,
            ],
            capture_output=True,
            timeout=10,
        )
        if os.path.exists(tmp_path):
            os.replace(tmp_path, frame_path)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def align_frames_to_transcript(frames: list, segments: list) -> list:
    """Align each frame to its nearest transcript segment."""
    if not segments:
        return [{"path": f["path"], "timestamp": f["timestamp"], "nearest_text": ""} for f in frames]

    aligned = []
    for frame in frames:
        ts = frame["timestamp"]
        nearest = min(segments, key=lambda s: abs(s.get("start", 0) - ts))
        aligned.append({
            "path": frame["path"],
            "timestamp": ts,
            "nearest_text": nearest.get("text", ""),
        })
    return aligned
