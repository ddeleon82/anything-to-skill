"""Website content extraction — fetch, parse, extract metadata."""
import json
import re
import subprocess
from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class WebExtraction:
    url: str
    text: str
    metadata: dict
    diagnostic: dict


def extract_web_content(url: str) -> Optional[WebExtraction]:
    """Extract content from a website URL."""
    if not url or not url.startswith(("http://", "https://")):
        return None

    text, metadata = _fetch_and_parse(url)
    if not text:
        return None

    return WebExtraction(
        url=url,
        text=text,
        metadata=metadata,
        diagnostic={
            "source_type": "website",
            "content_length": len(text),
            "word_count": len(text.split()),
            "extraction_method": "curl_html_parse",
        },
    )


def _fetch_and_parse(url: str) -> tuple:
    """Fetch URL content and extract text + metadata."""
    try:
        result = subprocess.run(
            ["curl", "-sL", "-H", "User-Agent: anything-to-skill/1.0", url],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode != 0 or not result.stdout:
            return None, {}

        html = result.stdout
        title = _extract_title(html)
        text = _html_to_text(html)
        date = _extract_date(html)

        metadata = {
            "title": title,
            "url": url,
            "publish_date": date,
            "fetched_at": datetime.now().isoformat(),
        }
        return text, metadata
    except Exception:
        return None, {}


def _extract_title(html: str) -> str:
    """Extract page title from HTML."""
    match = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    return match.group(1).strip() if match else ""


def _html_to_text(html: str) -> str:
    """Convert HTML to plain text, preserving structure."""
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", html, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<h[1-6][^>]*>(.*?)</h[1-6]>", r"\n## \1\n", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<li[^>]*>(.*?)</li>", r"\n- \1", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<p[^>]*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _extract_date(html: str) -> str:
    """Try to extract publish date from meta tags or content."""
    patterns = [
        r'<meta[^>]*property="article:published_time"[^>]*content="([^"]+)"',
        r'<meta[^>]*name="date"[^>]*content="([^"]+)"',
        r'<time[^>]*datetime="([^"]+)"',
    ]
    for pattern in patterns:
        match = re.search(pattern, html, re.IGNORECASE)
        if match:
            return match.group(1)[:10]
    return ""
