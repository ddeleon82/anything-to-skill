import pytest
from unittest.mock import patch, MagicMock
from scripts.extract_web import extract_web_content, WebExtraction


class TestExtractWebContent:
    @patch("scripts.extract_web.subprocess.run")
    def test_returns_content_and_metadata(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout='<html><head><title>Deploy Guide</title></head><body><h1>Deploy Guide</h1><p>Step 1: Install the CLI</p><p>Step 2: Configure settings</p><p>Step 3: Deploy to production</p></body></html>',
        )
        result = extract_web_content("https://docs.example.com/deploy")
        assert result is not None
        assert "Deploy Guide" in result.metadata.get("title", "")
        assert len(result.text) > 0

    def test_returns_none_for_empty_url(self):
        result = extract_web_content("")
        assert result is None

    def test_returns_none_for_invalid_url(self):
        result = extract_web_content("not-a-url")
        assert result is None
