import pytest
import os
from unittest.mock import patch, MagicMock
from scripts.pipeline import run_pipeline, PipelineResult
from scripts.router import InputType
from scripts.extract_video import TranscriptResult
from scripts.extract_web import WebExtraction
from scripts.evaluate import ContentVerdict
from scripts.dedup import DedupRecommendation
from scripts.validate import ValidationResult


class TestRunPipeline:
    def test_invalid_input_returns_error(self):
        result = run_pipeline("random gibberish")
        assert result.success is False
        assert len(result.errors) > 0

    @patch("scripts.pipeline.extract_web_content")
    @patch("scripts.pipeline.detect_input_type")
    @patch("scripts.pipeline.evaluate_content")
    @patch("scripts.pipeline.scan_installed_skills")
    @patch("scripts.pipeline.check_duplicates")
    @patch("scripts.pipeline.check_freshness")
    @patch("scripts.pipeline.validate_skill_output")
    def test_website_pipeline(self, mock_validate, mock_freshness, mock_dedup,
                               mock_scan, mock_evaluate, mock_detect, mock_web):
        mock_detect.return_value = InputType.WEBSITE
        mock_web.return_value = WebExtraction(
            url="https://example.com",
            text="Install the CLI tool. Configure the settings. Run the deploy command. " * 20,
            metadata={"title": "Deploy Guide", "url": "https://example.com", "publish_date": "2026-01-15", "fetched_at": "2026-03-29"},
            diagnostic={},
        )
        mock_evaluate.return_value = ContentVerdict.PASS
        mock_scan.return_value = []
        mock_dedup.return_value = {"recommendation": DedupRecommendation.WRITE_NEW, "reason": "No existing skills", "matching_skill": None}
        mock_freshness.return_value = None
        mock_validate.return_value = ValidationResult(valid=True)

        result = run_pipeline("https://example.com/deploy")
        assert result.success is True
        assert result.output_path is not None
        assert os.path.exists(result.output_path)
        # Cleanup
        import shutil
        skill_dir = os.path.dirname(result.output_path)
        shutil.rmtree(skill_dir, ignore_errors=True)

    def test_empty_input_returns_error(self):
        result = run_pipeline("")
        assert result.success is False

    @patch("scripts.pipeline.detect_input_type")
    @patch("scripts.pipeline._extract")
    @patch("scripts.pipeline.evaluate_content")
    def test_rejected_content(self, mock_evaluate, mock_extract, mock_detect):
        mock_detect.return_value = InputType.WEBSITE
        mock_extract.return_value = {"text": "Short text", "metadata": {}}
        mock_evaluate.return_value = ContentVerdict.REJECT
        result = run_pipeline("https://example.com")
        assert result.success is False
        assert any("rejected" in e.lower() for e in result.errors)

    @patch("scripts.pipeline.detect_input_type")
    @patch("scripts.pipeline._extract")
    @patch("scripts.pipeline.evaluate_content")
    @patch("scripts.pipeline.scan_installed_skills")
    @patch("scripts.pipeline.check_duplicates")
    @patch("scripts.pipeline.check_freshness")
    @patch("scripts.pipeline.validate_skill_output")
    def test_discovery_mode_triggers(self, mock_validate, mock_freshness, mock_dedup,
                                      mock_scan, mock_evaluate, mock_extract, mock_detect):
        mock_detect.return_value = InputType.WEBSITE
        mock_extract.return_value = {
            "text": "Look at this result. " * 30,
            "metadata": {"title": "Demo", "publish_date": ""},
        }
        mock_evaluate.return_value = ContentVerdict.DISCOVERY
        mock_scan.return_value = []
        mock_dedup.return_value = {"recommendation": DedupRecommendation.WRITE_NEW, "reason": "", "matching_skill": None}
        mock_freshness.return_value = "Source age unknown"
        mock_validate.return_value = ValidationResult(valid=True)

        result = run_pipeline("https://example.com/demo")
        assert result.discovery_mode is True
        # Cleanup
        if result.output_path:
            import shutil
            shutil.rmtree(os.path.dirname(result.output_path), ignore_errors=True)

    @patch("scripts.pipeline.detect_input_type")
    @patch("scripts.pipeline._extract")
    @patch("scripts.pipeline.evaluate_content")
    @patch("scripts.pipeline.scan_installed_skills")
    @patch("scripts.pipeline.check_duplicates")
    @patch("scripts.pipeline.check_freshness")
    @patch("scripts.pipeline.validate_skill_output")
    def test_diagnostic_always_generated(self, mock_validate, mock_freshness, mock_dedup,
                                          mock_scan, mock_evaluate, mock_extract, mock_detect):
        mock_detect.return_value = InputType.WEBSITE
        mock_extract.return_value = {
            "text": "Install node. Configure app. Deploy to prod. " * 20,
            "metadata": {"title": "Test Skill", "publish_date": "2026-03-01"},
        }
        mock_evaluate.return_value = ContentVerdict.PASS
        mock_scan.return_value = []
        mock_dedup.return_value = {"recommendation": DedupRecommendation.WRITE_NEW, "reason": "", "matching_skill": None}
        mock_freshness.return_value = None
        mock_validate.return_value = ValidationResult(valid=True)

        result = run_pipeline("https://example.com/test")
        assert result.diagnostic_path is not None
        assert os.path.exists(result.diagnostic_path)
        # Cleanup
        if result.output_path:
            import shutil
            shutil.rmtree(os.path.dirname(result.output_path), ignore_errors=True)

    @patch("scripts.pipeline.detect_input_type")
    @patch("scripts.pipeline._extract")
    @patch("scripts.pipeline.evaluate_content")
    @patch("scripts.pipeline.scan_installed_skills")
    @patch("scripts.pipeline.check_duplicates")
    @patch("scripts.pipeline.check_freshness")
    @patch("scripts.pipeline.validate_skill_output")
    def test_dedup_warning_on_neither(self, mock_validate, mock_freshness, mock_dedup,
                                      mock_scan, mock_evaluate, mock_extract, mock_detect):
        mock_detect.return_value = InputType.WEBSITE
        mock_extract.return_value = {
            "text": "Install something. Configure it. Run it. " * 20,
            "metadata": {"title": "Existing Skill", "publish_date": "2026-01-01"},
        }
        mock_evaluate.return_value = ContentVerdict.PASS
        mock_scan.return_value = [{"name": "existing-skill", "description": "some skill", "path": "/fake"}]
        mock_dedup.return_value = {
            "recommendation": DedupRecommendation.NEITHER,
            "reason": "Exact match",
            "matching_skill": "existing-skill",
        }
        mock_freshness.return_value = None
        mock_validate.return_value = ValidationResult(valid=True)

        result = run_pipeline("https://example.com/existing")
        assert any("existing" in w.lower() or "skill" in w.lower() for w in result.warnings)
        # Cleanup
        if result.output_path:
            import shutil
            shutil.rmtree(os.path.dirname(result.output_path), ignore_errors=True)

    @patch("scripts.pipeline.detect_input_type")
    @patch("scripts.pipeline._extract")
    @patch("scripts.pipeline.evaluate_content")
    @patch("scripts.pipeline.scan_installed_skills")
    @patch("scripts.pipeline.check_duplicates")
    @patch("scripts.pipeline.check_freshness")
    @patch("scripts.pipeline.validate_skill_output")
    def test_freshness_warning_propagated(self, mock_validate, mock_freshness, mock_dedup,
                                          mock_scan, mock_evaluate, mock_extract, mock_detect):
        mock_detect.return_value = InputType.WEBSITE
        mock_extract.return_value = {
            "text": "Install tool. Configure settings. Run command. " * 20,
            "metadata": {"title": "Old Guide", "publish_date": "2023-01-01"},
        }
        mock_evaluate.return_value = ContentVerdict.PASS
        mock_scan.return_value = []
        mock_dedup.return_value = {"recommendation": DedupRecommendation.WRITE_NEW, "reason": "", "matching_skill": None}
        mock_freshness.return_value = "Source is older than 12 months"
        mock_validate.return_value = ValidationResult(valid=True)

        result = run_pipeline("https://example.com/old-guide")
        assert any("older" in w.lower() or "12 months" in w.lower() for w in result.warnings)
        # Cleanup
        if result.output_path:
            import shutil
            shutil.rmtree(os.path.dirname(result.output_path), ignore_errors=True)

    @patch("scripts.pipeline.detect_input_type")
    @patch("scripts.pipeline._extract")
    @patch("scripts.pipeline.evaluate_content")
    def test_extraction_failure_returns_error(self, mock_evaluate, mock_extract, mock_detect):
        mock_detect.return_value = InputType.WEBSITE
        mock_extract.return_value = None
        mock_evaluate.return_value = ContentVerdict.PASS

        result = run_pipeline("https://example.com/fail")
        assert result.success is False
        assert any("extraction" in e.lower() for e in result.errors)

    @patch("scripts.pipeline.detect_input_type")
    @patch("scripts.pipeline._extract")
    @patch("scripts.pipeline.evaluate_content")
    def test_empty_text_returns_error(self, mock_evaluate, mock_extract, mock_detect):
        mock_detect.return_value = InputType.WEBSITE
        mock_extract.return_value = {"text": "", "metadata": {}}
        mock_evaluate.return_value = ContentVerdict.PASS

        result = run_pipeline("https://example.com/empty")
        assert result.success is False
        assert any("no text" in e.lower() for e in result.errors)
