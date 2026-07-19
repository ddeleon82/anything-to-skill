"""Input router - detects source type from URL or file path."""
import re
from enum import Enum
from typing import Optional


class InputType(Enum):
    YOUTUBE = "youtube"
    YOUTUBE_PLAYLIST = "youtube_playlist"
    SOCIAL_CLIP = "social_clip"
    WEBSITE = "website"
    PDF = "pdf"
    LOCAL_VIDEO = "local_video"
    INSUFFICIENT = "insufficient"


# Patterns ordered by specificity (most specific first)
YOUTUBE_PLAYLIST_RE = re.compile(r"youtube\.com/playlist\?list=")
YOUTUBE_RE = re.compile(r"(youtube\.com/watch|youtu\.be/|youtube\.com/shorts/)")
TIKTOK_RE = re.compile(r"tiktok\.com/.+/video/")
INSTAGRAM_RE = re.compile(r"instagram\.com/(reel|p)/")
X_RE = re.compile(r"(twitter\.com|x\.com)/.+/status/")
PDF_RE = re.compile(r"\.pdf$", re.IGNORECASE)
LOCAL_VIDEO_RE = re.compile(r"\.(mp4|mov|webm|avi|mkv)$", re.IGNORECASE)


def is_x_status_url(source: Optional[str]) -> bool:
    """Return True when the source is an X or Twitter status URL."""
    if not source or not isinstance(source, str):
        return False
    return bool(X_RE.search(source.strip()))


def detect_input_type(source: Optional[str]) -> InputType:
    """Detect the input type from a URL or file path."""
    if not source or not isinstance(source, str):
        return InputType.INSUFFICIENT

    source = source.strip()
    if not source:
        return InputType.INSUFFICIENT

    # YouTube playlist before generic YouTube (more specific first)
    if YOUTUBE_PLAYLIST_RE.search(source):
        return InputType.YOUTUBE_PLAYLIST

    if YOUTUBE_RE.search(source):
        return InputType.YOUTUBE

    # Social media clips
    if TIKTOK_RE.search(source) or INSTAGRAM_RE.search(source) or X_RE.search(source):
        return InputType.SOCIAL_CLIP

    # PDF (URL or local path)
    if PDF_RE.search(source):
        return InputType.PDF

    # Local video file
    if LOCAL_VIDEO_RE.search(source):
        return InputType.LOCAL_VIDEO

    # Any remaining URL is treated as a website
    if source.startswith(("http://", "https://")):
        return InputType.WEBSITE

    return InputType.INSUFFICIENT
