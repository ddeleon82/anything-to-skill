import pytest
from unittest.mock import patch, MagicMock
from scripts.extract_video import (
    extract_subtitles_yt_dlp,
    extract_subtitles_api,
    extract_transcript,
    TranscriptResult,
    extract_frames,
    align_frames_to_transcript,
)


class TestExtractSubtitlesApi:
    @patch("scripts.extract_video.YouTubeTranscriptApi")
    def test_returns_transcript_text(self, mock_api):
        mock_api.get_transcript.return_value = [
            {"text": "Hello world", "start": 0.0, "duration": 2.0},
            {"text": "This is a tutorial", "start": 2.0, "duration": 3.0},
        ]
        result = extract_subtitles_api("dQw4w9WgXcQ")
        assert result.text == "Hello world\nThis is a tutorial"
        assert result.segments[0]["start"] == 0.0
        assert result.method == "youtube_transcript_api"

    @patch("scripts.extract_video.YouTubeTranscriptApi")
    def test_returns_none_on_failure(self, mock_api):
        mock_api.get_transcript.side_effect = Exception("No transcript")
        result = extract_subtitles_api("invalid_id")
        assert result is None


class TestExtractSubtitlesYtDlp:
    @patch("scripts.extract_video.subprocess.run")
    def test_returns_transcript_from_vtt(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0)
        with patch("scripts.extract_video.parse_vtt_file") as mock_parse:
            mock_parse.return_value = TranscriptResult(
                text="Step one\nStep two",
                segments=[
                    {"text": "Step one", "start": 0.0},
                    {"text": "Step two", "start": 5.0},
                ],
                method="yt-dlp",
            )
            result = extract_subtitles_yt_dlp("https://youtube.com/watch?v=test")
            assert result.text == "Step one\nStep two"
            assert result.method == "yt-dlp"


class TestExtractTranscript:
    @patch("scripts.extract_video.extract_subtitles_api")
    def test_uses_api_first(self, mock_api):
        mock_api.return_value = TranscriptResult(
            text=" ".join(["word"] * 60), segments=[], method="youtube_transcript_api"
        )
        result = extract_transcript("https://youtube.com/watch?v=dQw4w9WgXcQ")
        assert result.method == "youtube_transcript_api"

    @patch("scripts.extract_video.extract_subtitles_api")
    @patch("scripts.extract_video.extract_subtitles_yt_dlp")
    def test_falls_back_to_yt_dlp(self, mock_ytdlp, mock_api):
        mock_api.return_value = None
        mock_ytdlp.return_value = TranscriptResult(
            text=" ".join(["word"] * 60), segments=[], method="yt-dlp"
        )
        result = extract_transcript("https://youtube.com/watch?v=dQw4w9WgXcQ")
        assert result.method == "yt-dlp"

    @patch("scripts.extract_video.extract_subtitles_api")
    @patch("scripts.extract_video.extract_subtitles_yt_dlp")
    def test_returns_none_when_all_fail(self, mock_ytdlp, mock_api):
        mock_api.return_value = None
        mock_ytdlp.return_value = None
        result = extract_transcript("https://youtube.com/watch?v=dQw4w9WgXcQ")
        assert result is None


class TestExtractFrames:
    @patch("scripts.extract_video.subprocess.run")
    def test_returns_frames_on_success(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stdout="scene_score=0.5\nscene_score=0.8\n")
        with patch("scripts.extract_video.glob.glob") as mock_glob:
            mock_glob.return_value = ["/tmp/frame_001.jpg", "/tmp/frame_002.jpg"]
            with patch("scripts.extract_video._get_frame_timestamps") as mock_ts:
                mock_ts.return_value = [1.5, 15.2]
                result = extract_frames("https://youtube.com/watch?v=test", "/tmp")
                assert result.count == 2
                assert result.threshold == 0.3

    @patch("scripts.extract_video.subprocess.run")
    def test_lowers_threshold_on_zero_frames(self, mock_run):
        # First call returns 0 frames, second returns frames
        mock_run.return_value = MagicMock(returncode=0, stdout="")
        with patch("scripts.extract_video.glob.glob") as mock_glob:
            mock_glob.side_effect = [[], ["/tmp/frame_001.jpg"]]
            with patch("scripts.extract_video._get_frame_timestamps") as mock_ts:
                mock_ts.return_value = [5.0]
                result = extract_frames("https://youtube.com/watch?v=test", "/tmp")
                assert result.threshold == 0.15


class TestAlignFramesToTranscript:
    def test_aligns_frame_to_nearest_segment(self):
        frames = [{"path": "/tmp/f1.jpg", "timestamp": 2.5}]
        segments = [
            {"text": "First part", "start": 0.0},
            {"text": "Second part", "start": 2.0},
            {"text": "Third part", "start": 5.0},
        ]
        aligned = align_frames_to_transcript(frames, segments)
        assert aligned[0]["nearest_text"] == "Second part"
