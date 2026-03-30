import pytest
from unittest.mock import patch, MagicMock
from scripts.extract_pdf import extract_pdf_content, PdfExtraction


class TestExtractPdfContent:
    def test_returns_none_for_nonexistent_file(self):
        result = extract_pdf_content("/nonexistent/file.pdf")
        assert result is None

    def test_returns_none_for_non_pdf(self):
        result = extract_pdf_content("/some/file.txt")
        assert result is None

    def test_returns_none_for_empty_string(self):
        result = extract_pdf_content("")
        assert result is None
