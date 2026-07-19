"""X post extraction via the Xquik API."""
import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


X_STATUS_RE = re.compile(r"https?://(?:www\.)?(?:twitter\.com|x\.com)/[^/\s]+/status/(\d+)")
XQUIK_API_BASE = "https://xquik.com/api/v1"


@dataclass
class XExtraction:
    url: str
    text: str
    metadata: dict
    diagnostic: dict


def extract_tweet_id(url: str) -> Optional[str]:
    """Extract a numeric tweet ID from an X status URL."""
    if not url:
        return None
    match = X_STATUS_RE.search(url)
    if not match:
        return None
    return match.group(1)


def extract_x_status_content(url: str) -> Optional[XExtraction]:
    """Fetch an X status URL through Xquik when XQUIK_API_KEY is configured."""
    tweet_id = extract_tweet_id(url)
    api_key = os.environ.get("XQUIK_API_KEY")
    if not tweet_id or not api_key:
        return None

    try:
        data = _fetch_tweet(tweet_id, api_key)
    except (OSError, urllib.error.URLError, json.JSONDecodeError):
        return None

    tweet = data.get("tweet") if isinstance(data, dict) else None
    if not isinstance(tweet, dict):
        return None

    tweet_text = str(tweet.get("text") or "").strip()
    if not tweet_text:
        return None

    author = data.get("author") if isinstance(data.get("author"), dict) else {}
    username = str(author.get("username") or "").strip()
    created_at = str(tweet.get("createdAt") or "").strip()
    metrics = _format_metrics(tweet)

    text_parts = []
    if username:
        text_parts.append(f"Author: @{username}")
    text_parts.append(f"Tweet ID: {tweet_id}")
    if created_at:
        text_parts.append(f"Created: {created_at}")
    if metrics:
        text_parts.append(f"Metrics: {metrics}")
    text_parts.append("")
    text_parts.append(tweet_text)
    text = "\n".join(text_parts)

    title = f"X post {tweet_id}"
    if username:
        title = f"X post by @{username}"

    return XExtraction(
        url=url,
        text=text,
        metadata={
            "title": title,
            "url": url,
            "tweet_id": tweet_id,
            "author": username,
            "publish_date": created_at[:10],
            "fetched_at": datetime.now().isoformat(),
            "extraction_method": "xquik_tweet_lookup",
        },
        diagnostic={
            "source_type": "x_status",
            "content_length": len(text),
            "word_count": len(text.split()),
            "extraction_method": "xquik_tweet_lookup",
        },
    )


def _fetch_tweet(tweet_id: str, api_key: str) -> dict:
    request = urllib.request.Request(
        f"{XQUIK_API_BASE}/x/tweets/{tweet_id}",
        headers={
            "Accept": "application/json",
            "User-Agent": "anything-to-skill/1.0",
            "x-api-key": api_key,
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def _format_metrics(tweet: dict) -> str:
    metric_keys = (
        ("likeCount", "likes"),
        ("replyCount", "replies"),
        ("retweetCount", "retweets"),
        ("quoteCount", "quotes"),
        ("bookmarkCount", "bookmarks"),
        ("viewCount", "views"),
    )
    parts = []
    for key, label in metric_keys:
        value = tweet.get(key)
        if isinstance(value, int):
            parts.append(f"{label}={value}")
    return ", ".join(parts)
