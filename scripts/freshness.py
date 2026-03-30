"""Freshness detection — warns when source content is older than 12 months."""

from datetime import datetime, timedelta
from typing import Optional


_FORMATS = [
    "%Y-%m-%d",
    "%Y%m%d",
    "%Y-%m-%dT%H:%M:%S.%f",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%dT%H:%M:%S%z",
    "%Y-%m-%dT%H:%M:%S.%f%z",
]

_THRESHOLD_DAYS = 365  # ~12 months


def check_freshness(publish_date_str: Optional[str]) -> Optional[str]:
    """Check whether a publish date is within the 12-month freshness window.

    Args:
        publish_date_str: Date string in YYYY-MM-DD, YYYYMMDD, or ISO 8601 format.

    Returns:
        None if the date is fresh (within 12 months).
        A warning string if the date is older than 12 months.
        A warning string noting unknown age if the date cannot be parsed or is empty.
    """
    if not publish_date_str:
        return "Warning: publish date is unknown — content age cannot be verified."

    parsed: Optional[datetime] = None
    for fmt in _FORMATS:
        try:
            parsed = datetime.strptime(publish_date_str.strip(), fmt)
            break
        except ValueError:
            continue

    # Try fromisoformat as a fallback (handles timezone-aware strings in Python 3.7+)
    if parsed is None:
        try:
            parsed = datetime.fromisoformat(publish_date_str.strip())
        except (ValueError, AttributeError):
            pass

    if parsed is None:
        return f"Warning: could not parse publish date '{publish_date_str}' — unknown age."

    # Strip tzinfo for comparison if present
    parsed_naive = parsed.replace(tzinfo=None)
    age_days = (datetime.now() - parsed_naive).days

    if age_days > _THRESHOLD_DAYS:
        months_old = round(age_days / 30)
        return (
            f"Warning: source content is approximately {months_old} months old "
            f"and may contain stale information (APIs, tools, or workflows may have changed)."
        )

    return None
