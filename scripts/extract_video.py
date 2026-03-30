"""Video extraction — 3-tier fallback chain with cleanup.

Tier 1: Video download + ffmpeg interval extraction (DEFAULT, most robust)
Tier 2: Playwright browser capture (FALLBACK for non-YouTube or blocked downloads)
Tier 3: Transcript only (LAST RESORT — misses ~30-40% of visual content)
"""
import glob
import json
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TranscriptResult:
    text: str
    segments: list
    method: str  # "yt-dlp-vtt", "whisper"


@dataclass
class FrameResult:
    frames: list  # List of {"path": str, "timestamp": float}
    method: str  # "ffmpeg-interval", "playwright"
    count: int


@dataclass
class VideoExtraction:
    url: str
    transcript: Optional[TranscriptResult]
    frames: Optional[FrameResult]
    metadata: dict
    diagnostic: dict
    tier_used: int  # 1, 2, or 3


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


# ---------------------------------------------------------------------------
# Metadata
# ---------------------------------------------------------------------------

def extract_metadata(url: str) -> dict:
    """Extract video metadata using yt-dlp --dump-json."""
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
    return {
        "title": "", "author": "", "publish_date": "",
        "duration": 0, "description": "", "chapters": [],
    }


# ---------------------------------------------------------------------------
# Transcript extraction (separate from video/frames)
# ---------------------------------------------------------------------------

def extract_transcript(url: str) -> Optional[TranscriptResult]:
    """Extract transcript via yt-dlp VTT download. Falls back to Whisper."""
    # Primary: yt-dlp auto-sub download
    result = _extract_transcript_vtt(url)
    if result and len(result.text.split()) > 50:
        return result

    # Fallback: Whisper (requires audio download)
    return _extract_transcript_whisper(url)


def _extract_transcript_vtt(url: str) -> Optional[TranscriptResult]:
    """Download auto-generated VTT subtitles via yt-dlp."""
    with tempfile.TemporaryDirectory() as tmpdir:
        output_template = os.path.join(tmpdir, "subs")
        try:
            subprocess.run(
                [
                    "yt-dlp",
                    "--write-auto-sub",
                    "--sub-lang", "en",
                    "--skip-download",
                    "--sub-format", "vtt",
                    "-o", output_template,
                    url,
                ],
                capture_output=True,
                timeout=60,
            )
            # Try expected path first
            expected = output_template + ".en.vtt"
            result = _parse_vtt_file(expected)
            if result:
                return result
            # Scan for any VTT file
            for f in os.listdir(tmpdir):
                if f.endswith(".vtt"):
                    return _parse_vtt_file(os.path.join(tmpdir, f))
        except Exception:
            pass
    return None


def _parse_vtt_file(vtt_path: str) -> Optional[TranscriptResult]:
    """Parse a VTT subtitle file into text and timed segments."""
    if not os.path.exists(vtt_path):
        return None
    try:
        with open(vtt_path, "r", encoding="utf-8") as f:
            content = f.read()

        segments = []
        current_start = 0.0
        lines = []
        seen = set()

        for line in content.split("\n"):
            line = line.strip()
            if not line or line.startswith("WEBVTT") or line.isdigit():
                continue
            if "-->" in line:
                # Parse timestamp: HH:MM:SS.mmm
                ts_match = re.match(r"(\d+):(\d+):(\d+)\.(\d+)", line)
                if ts_match:
                    h, m, s, ms = ts_match.groups()
                    current_start = int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000
                continue
            clean = re.sub(r"<[^>]+>", "", line)
            if clean and clean not in seen:
                lines.append(clean)
                seen.add(clean)
                segments.append({"text": clean, "start": current_start})

        text = "\n".join(lines)
        return TranscriptResult(text=text, segments=segments, method="yt-dlp-vtt")
    except Exception:
        return None


def _extract_transcript_whisper(url: str) -> Optional[TranscriptResult]:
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


# ---------------------------------------------------------------------------
# Tier 1: Video download + ffmpeg interval extraction
# ---------------------------------------------------------------------------

def extract_frames_tier1(
    url: str, output_dir: str, interval: int = 15, width: int = 1920
) -> Optional[FrameResult]:
    """Download video at 720p, extract frames at fixed intervals, delete video.

    Args:
        url: Video URL
        output_dir: Directory to write frame JPGs
        interval: Seconds between frames (default 15)
        width: Output frame width in pixels (default 1920)

    Returns:
        FrameResult on success, None on failure
    """
    video_path = os.path.join(output_dir, "video.mp4")

    # Download at 720p max
    try:
        result = subprocess.run(
            [
                "yt-dlp",
                "-f", "bestvideo[height<=720]+bestaudio/best[height<=720]",
                "--merge-output-format", "mp4",
                "-o", video_path,
                url,
            ],
            capture_output=True,
            timeout=300,
        )
        if not os.path.exists(video_path):
            return None
    except Exception:
        return None

    # Extract frames at interval
    try:
        os.makedirs(os.path.join(output_dir, "frames"), exist_ok=True)
        frame_pattern = os.path.join(output_dir, "frames", "frame-%03d.jpg")
        subprocess.run(
            [
                "ffmpeg", "-i", video_path,
                "-vf", f"fps=1/{interval},scale={width}:-1",
                "-q:v", "2",
                frame_pattern,
            ],
            capture_output=True,
            timeout=300,
        )
    except Exception:
        _cleanup_video(video_path)
        return None

    # MANDATORY: Delete video file immediately
    _cleanup_video(video_path)

    # Collect frame paths with timestamps
    frame_dir = os.path.join(output_dir, "frames")
    frame_files = sorted(glob.glob(os.path.join(frame_dir, "frame-*.jpg")))
    if not frame_files:
        return None

    frames = [
        {"path": f, "timestamp": i * interval}
        for i, f in enumerate(frame_files)
    ]
    return FrameResult(frames=frames, method="ffmpeg-interval", count=len(frames))


def _cleanup_video(video_path: str):
    """Delete video file. Called immediately after frame extraction."""
    try:
        if os.path.exists(video_path):
            os.remove(video_path)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Tier 2: Playwright browser capture (fallback)
# ---------------------------------------------------------------------------

PLAYWRIGHT_CAPTURE_SCRIPT = """
import { chromium } from 'playwright';

const [,, videoId, outputDir, intervalStr, startStr, maxStr] = process.argv;
const interval = parseInt(intervalStr) || 15;
const start = parseInt(startStr) || 0;
const maxFrames = parseInt(maxStr) || 60;

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });

  await page.goto(`https://www.youtube.com/watch?v=${videoId}`, { waitUntil: 'networkidle' });

  // Dismiss consent/cookie dialogs
  try {
    await page.click('button[aria-label="Accept all"]', { timeout: 3000 });
  } catch {}

  // Wait for player and start playback
  await page.waitForSelector('video', { timeout: 10000 });
  await page.evaluate(() => {
    const v = document.querySelector('video');
    if (v) { v.muted = true; v.play(); }
  });
  await page.waitForTimeout(2000);

  let captured = 0;
  for (let t = start; captured < maxFrames; t += interval) {
    try {
      await page.evaluate((seekTo) => {
        const v = document.querySelector('video');
        if (v) v.currentTime = seekTo;
      }, t);
      await page.waitForTimeout(1500);
      const pad = String(captured).padStart(3, '0');
      await page.screenshot({ path: `${outputDir}/frame-${pad}.png`, fullPage: false });
      captured++;
    } catch (e) {
      console.error(`Failed at t=${t}: ${e.message}`);
      break;
    }
  }

  await browser.close();
  console.log(`Captured ${captured} frames`);
})();
""".strip()


def extract_frames_tier2(
    url: str, output_dir: str, interval: int = 15, max_frames: int = 60
) -> Optional[FrameResult]:
    """Capture frames from YouTube player using Playwright.

    Known limitation: YouTube player crashes after ~12-13 rapid seeks.
    Use only as fallback when Tier 1 fails.
    """
    video_id = extract_video_id(url)
    if not video_id:
        return None

    # Write capture script to /tmp
    script_path = "/tmp/yt-capture.mjs"
    try:
        with open(script_path, "w") as f:
            f.write(PLAYWRIGHT_CAPTURE_SCRIPT)
    except Exception:
        return None

    frame_dir = os.path.join(output_dir, "frames")
    os.makedirs(frame_dir, exist_ok=True)

    try:
        result = subprocess.run(
            [
                "node", script_path,
                video_id, frame_dir,
                str(interval), "0", str(max_frames),
            ],
            capture_output=True,
            text=True,
            timeout=300,
        )
    except Exception:
        return None

    frame_files = sorted(glob.glob(os.path.join(frame_dir, "frame-*.png")))
    if not frame_files:
        return None

    frames = [
        {"path": f, "timestamp": i * interval}
        for i, f in enumerate(frame_files)
    ]
    return FrameResult(frames=frames, method="playwright", count=len(frames))


# ---------------------------------------------------------------------------
# Full extraction with fallback chain
# ---------------------------------------------------------------------------

def extract_video_full(url: str, output_dir: str) -> VideoExtraction:
    """Run the full 3-tier extraction pipeline.

    Returns a VideoExtraction with whatever succeeded.
    Tier 1 (download+ffmpeg) → Tier 2 (Playwright) → Tier 3 (transcript only).
    """
    metadata = extract_metadata(url)
    transcript = extract_transcript(url)
    diagnostic = {"url": url, "tiers_attempted": [], "tier_used": 0}

    # Tier 1: Download + ffmpeg
    diagnostic["tiers_attempted"].append("tier1_ffmpeg")
    frames = extract_frames_tier1(url, output_dir)
    if frames and frames.count > 0:
        diagnostic["tier_used"] = 1
        diagnostic["frame_count"] = frames.count
        diagnostic["frame_method"] = "ffmpeg-interval"
        return VideoExtraction(
            url=url, transcript=transcript, frames=frames,
            metadata=metadata, diagnostic=diagnostic, tier_used=1,
        )

    # Tier 2: Playwright
    diagnostic["tiers_attempted"].append("tier2_playwright")
    frames = extract_frames_tier2(url, output_dir)
    if frames and frames.count > 0:
        diagnostic["tier_used"] = 2
        diagnostic["frame_count"] = frames.count
        diagnostic["frame_method"] = "playwright"
        return VideoExtraction(
            url=url, transcript=transcript, frames=frames,
            metadata=metadata, diagnostic=diagnostic, tier_used=2,
        )

    # Tier 3: Transcript only
    diagnostic["tiers_attempted"].append("tier3_transcript_only")
    diagnostic["tier_used"] = 3
    diagnostic["frame_count"] = 0
    diagnostic["frame_method"] = "none"
    diagnostic["warning"] = "Transcript-only mode: ~30-40% of visual content is missing"
    return VideoExtraction(
        url=url, transcript=transcript, frames=None,
        metadata=metadata, diagnostic=diagnostic, tier_used=3,
    )


# ---------------------------------------------------------------------------
# Frame-transcript alignment
# ---------------------------------------------------------------------------

def align_frames_to_transcript(frames: list, segments: list) -> list:
    """Align each frame to its nearest transcript segment by timestamp."""
    if not segments:
        return [
            {"path": f["path"], "timestamp": f["timestamp"], "nearest_text": ""}
            for f in frames
        ]

    aligned = []
    for frame in frames:
        ts = frame["timestamp"]
        nearest = min(segments, key=lambda s: abs(s.get("start", 0) - ts))
        gap = abs(nearest.get("start", 0) - ts)
        aligned.append({
            "path": frame["path"],
            "timestamp": ts,
            "nearest_text": nearest.get("text", ""),
            "alignment_gap": gap,
            "between_segments": gap > 5.0,
        })
    return aligned


# ---------------------------------------------------------------------------
# Cleanup
# ---------------------------------------------------------------------------

def cleanup_temp_files(output_dir: str):
    """Delete all temp files created during extraction.

    Called after skill writing is complete.
    """
    try:
        if os.path.exists(output_dir) and output_dir.startswith("/tmp"):
            shutil.rmtree(output_dir)
    except Exception:
        pass

    # Clean up Playwright script if it exists
    script_path = "/tmp/yt-capture.mjs"
    try:
        if os.path.exists(script_path):
            os.remove(script_path)
    except Exception:
        pass
