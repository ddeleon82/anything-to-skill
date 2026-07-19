from scripts.router import detect_input_type, is_x_status_url, InputType

class TestDetectInputType:
    def test_youtube_url(self):
        assert detect_input_type("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == InputType.YOUTUBE

    def test_youtube_short_url(self):
        assert detect_input_type("https://youtu.be/dQw4w9WgXcQ") == InputType.YOUTUBE

    def test_youtube_playlist(self):
        assert detect_input_type("https://www.youtube.com/playlist?list=PLrAXtmErZgOeiKm4sgNOknGvNjby9efdf") == InputType.YOUTUBE_PLAYLIST

    def test_tiktok_url(self):
        assert detect_input_type("https://www.tiktok.com/@user/video/1234567890") == InputType.SOCIAL_CLIP

    def test_instagram_reel(self):
        assert detect_input_type("https://www.instagram.com/reel/ABC123/") == InputType.SOCIAL_CLIP

    def test_x_video(self):
        assert detect_input_type("https://x.com/user/status/1234567890") == InputType.SOCIAL_CLIP
        assert is_x_status_url("https://x.com/user/status/1234567890") is True

    def test_website_url(self):
        assert detect_input_type("https://docs.anthropic.com/en/docs/skills") == InputType.WEBSITE

    def test_pdf_file_path(self):
        assert detect_input_type("/Users/dom/docs/guide.pdf") == InputType.PDF

    def test_pdf_url(self):
        assert detect_input_type("https://example.com/guide.pdf") == InputType.PDF

    def test_local_video_mp4(self):
        assert detect_input_type("/Users/dom/videos/tutorial.mp4") == InputType.LOCAL_VIDEO

    def test_local_video_mov(self):
        assert detect_input_type("/Users/dom/videos/demo.mov") == InputType.LOCAL_VIDEO

    def test_local_video_webm(self):
        assert detect_input_type("./recording.webm") == InputType.LOCAL_VIDEO

    def test_empty_string(self):
        assert detect_input_type("") == InputType.INSUFFICIENT

    def test_random_text(self):
        assert detect_input_type("hello world") == InputType.INSUFFICIENT

    def test_none_input(self):
        assert detect_input_type(None) == InputType.INSUFFICIENT
