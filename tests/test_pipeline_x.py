from unittest.mock import patch

from scripts.pipeline import SourceExtraction, _extract_source
from scripts.router import InputType


class TestPipelineXRouting:
    @patch("scripts.pipeline._extract_video_source")
    @patch("scripts.pipeline._extract_x_status_source")
    @patch("scripts.pipeline.detect_input_type")
    def test_x_status_uses_xquik_before_video(self, mock_detect, mock_x_status, mock_video):
        mock_detect.return_value = InputType.SOCIAL_CLIP
        mock_x_status.return_value = SourceExtraction(
            url="https://x.com/user/status/1234567890",
            text="Install the tool and run the workflow.",
            metadata={"title": "X post"},
            transcript_method="xquik-tweet",
        )

        result = _extract_source("https://x.com/user/status/1234567890")

        assert result is mock_x_status.return_value
        mock_video.assert_not_called()

    @patch("scripts.pipeline._extract_video_source")
    @patch("scripts.pipeline._extract_x_status_source")
    @patch("scripts.pipeline.detect_input_type")
    def test_x_status_falls_back_to_video(self, mock_detect, mock_x_status, mock_video):
        mock_detect.return_value = InputType.SOCIAL_CLIP
        mock_x_status.return_value = None
        mock_video.return_value = SourceExtraction(
            url="https://x.com/user/status/1234567890",
            text="Video transcript.",
            metadata={"title": "Fallback"},
            transcript_method="yt-dlp-vtt",
        )

        result = _extract_source("https://x.com/user/status/1234567890")

        assert result is mock_video.return_value
