import json
from unittest.mock import MagicMock, patch

from scripts.extract_x import extract_tweet_id, extract_x_status_content


class TestExtractX:
    def test_extract_tweet_id_from_x_url(self):
        assert extract_tweet_id("https://x.com/user/status/1234567890") == "1234567890"

    def test_extract_tweet_id_from_twitter_url(self):
        assert extract_tweet_id("https://twitter.com/user/status/987654321") == "987654321"

    def test_returns_none_without_api_key(self, monkeypatch):
        monkeypatch.delenv("XQUIK_API_KEY", raising=False)
        assert extract_x_status_content("https://x.com/user/status/1234567890") is None

    @patch("scripts.extract_x.urllib.request.urlopen")
    def test_fetches_status_with_xquik(self, mock_urlopen, monkeypatch):
        monkeypatch.setenv("XQUIK_API_KEY", "test-key")
        payload = {
            "tweet": {
                "id": "1234567890",
                "text": "Install the tool, configure the key, and run the workflow.",
                "createdAt": "2026-06-23T00:00:00Z",
                "likeCount": 3,
                "replyCount": 1,
            },
            "author": {"username": "builder"},
        }
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(payload).encode("utf-8")
        mock_urlopen.return_value = response

        result = extract_x_status_content("https://x.com/builder/status/1234567890")

        assert result is not None
        assert result.metadata["tweet_id"] == "1234567890"
        assert result.metadata["author"] == "builder"
        assert result.metadata["publish_date"] == "2026-06-23"
        assert result.metadata["extraction_method"] == "xquik_tweet_lookup"
        assert "Install the tool" in result.text
        request = mock_urlopen.call_args.args[0]
        assert request.full_url == "https://xquik.com/api/v1/x/tweets/1234567890"
        assert request.headers["X-api-key"] == "test-key"
