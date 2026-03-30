import pytest
from datetime import datetime, timedelta
from scripts.freshness import check_freshness


class TestCheckFreshness:
    def test_recent_date_no_warning(self):
        # 6 months ago
        recent = (datetime.now() - timedelta(days=180)).strftime("%Y-%m-%d")
        assert check_freshness(recent) is None

    def test_old_date_returns_warning(self):
        # 14 months ago
        old = (datetime.now() - timedelta(days=425)).strftime("%Y-%m-%d")
        result = check_freshness(old)
        assert result is not None
        assert "old" in result.lower() or "stale" in result.lower() or "month" in result.lower()

    def test_very_old_date_returns_warning(self):
        result = check_freshness("2021-01-15")
        assert result is not None

    def test_no_date_returns_unknown(self):
        result = check_freshness("")
        assert result is not None
        assert "unknown" in result.lower()

    def test_none_date_returns_unknown(self):
        result = check_freshness(None)
        assert result is not None
        assert "unknown" in result.lower()

    def test_yyyymmdd_format(self):
        recent = (datetime.now() - timedelta(days=30)).strftime("%Y%m%d")
        assert check_freshness(recent) is None

    def test_iso8601_format(self):
        recent = (datetime.now() - timedelta(days=30)).isoformat()
        assert check_freshness(recent) is None
