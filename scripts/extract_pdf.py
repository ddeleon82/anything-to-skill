"""PDF content extraction — text + metadata."""
import os
import subprocess
from dataclasses import dataclass
from typing import Optional


@dataclass
class PdfExtraction:
    path: str
    text: str
    metadata: dict
    diagnostic: dict


def extract_pdf_content(path: str) -> Optional[PdfExtraction]:
    """Extract text content from a PDF file.

    Uses Python's built-in capabilities and pdftotext if available.
    Designed to work without heavy dependencies.
    """
    if not path or not path.lower().endswith(".pdf"):
        return None

    if not os.path.exists(path):
        return None

    text = _extract_text(path)
    if not text:
        return None

    metadata = _extract_metadata(path)

    return PdfExtraction(
        path=path,
        text=text,
        metadata=metadata,
        diagnostic={
            "source_type": "pdf",
            "content_length": len(text),
            "word_count": len(text.split()),
            "extraction_method": metadata.get("method", "unknown"),
        },
    )


def _extract_text(path: str) -> Optional[str]:
    """Extract text from PDF, trying multiple methods."""
    # Try pdftotext (poppler) first — best quality
    text = _try_pdftotext(path)
    if text and len(text.strip()) > 50:
        return text

    # Fallback: python strings extraction (very basic)
    text = _try_strings(path)
    if text and len(text.strip()) > 50:
        return text

    return None


def _try_pdftotext(path: str) -> Optional[str]:
    """Use pdftotext from poppler-utils."""
    try:
        result = subprocess.run(
            ["pdftotext", "-layout", path, "-"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode == 0:
            return result.stdout
    except FileNotFoundError:
        pass  # pdftotext not installed
    except Exception:
        pass
    return None


def _try_strings(path: str) -> Optional[str]:
    """Basic text extraction using strings command."""
    try:
        result = subprocess.run(
            ["strings", path],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode == 0:
            return result.stdout
    except Exception:
        pass
    return None


def _extract_metadata(path: str) -> dict:
    """Extract PDF metadata."""
    metadata = {
        "title": os.path.basename(path).replace(".pdf", ""),
        "path": path,
        "file_size": os.path.getsize(path),
        "method": "unknown",
    }

    # Try pdfinfo for metadata
    try:
        result = subprocess.run(
            ["pdfinfo", path],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            for line in result.stdout.split("\n"):
                if ":" in line:
                    key, _, value = line.partition(":")
                    key = key.strip().lower()
                    value = value.strip()
                    if key == "title" and value:
                        metadata["title"] = value
                    elif key == "author":
                        metadata["author"] = value
                    elif key in ("creationdate", "moddate"):
                        metadata["publish_date"] = value[:10]
            metadata["method"] = "pdftotext"
    except Exception:
        metadata["method"] = "strings"

    return metadata
