"""Pipeline orchestrator - 14-step extraction-to-skill pipeline with multi-source support."""
import os
import tempfile
from dataclasses import dataclass, field
from typing import Optional

from scripts.router import detect_input_type, is_x_status_url, InputType
from scripts.extract_video import (
    extract_video_full,
    cleanup_temp_files,
    FrameResult,
)
from scripts.extract_web import extract_web_content
from scripts.extract_pdf import extract_pdf_content
from scripts.extract_x import extract_x_status_content
from scripts.evaluate import evaluate_content, ContentVerdict
from scripts.dedup import scan_installed_skills, check_duplicates, DedupRecommendation
from scripts.freshness import check_freshness
from scripts.validate import validate_skill_output, generate_diagnostic, ValidationResult


@dataclass
class SourceExtraction:
    """Extraction results for a single source."""
    url: str
    text: str
    metadata: dict
    frames: Optional[FrameResult] = None
    transcript_method: str = "none"
    frame_method: str = "none"
    tier_used: int = 0
    temp_dir: Optional[str] = None


@dataclass
class PipelineResult:
    success: bool
    output_path: Optional[str] = None
    diagnostic_path: Optional[str] = None
    skill_content: Optional[str] = None
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    discovery_mode: bool = False
    dedup_recommendation: Optional[str] = None
    sources_processed: int = 0
    temp_dirs: list = field(default_factory=list)


MAX_RETRIES = 3


def run_pipeline(sources: list, mode: str = "autonomous") -> PipelineResult:
    """Run the full 14-step extraction-to-skill pipeline.

    Args:
        sources: List of URLs or file paths (supports single or multiple)
        mode: "autonomous" or "guided"

    Returns:
        PipelineResult with success status and output paths
    """
    if isinstance(sources, str):
        sources = [sources]

    result = PipelineResult(success=False)
    extractions = []

    # Steps 1-4: Collect, metadata, transcript, frames (per source)
    for source in sources:
        extraction = _extract_source(source)
        if extraction:
            extractions.append(extraction)
            result.temp_dirs.append(extraction.temp_dir)
        else:
            result.warnings.append(f"Extraction failed for: {source}")

    if not extractions:
        result.errors.append("All source extractions failed")
        _cleanup_all(result.temp_dirs)
        return result

    result.sources_processed = len(extractions)

    # Step 5-7: Analyze transcript + frames + cross-reference
    # (In skill invocation, this is done by subagents. Here we prepare the data.)
    primary = extractions[0]
    combined_text = primary.text
    combined_metadata = primary.metadata

    # Step 8: Multi-source merge (if multiple sources)
    if len(extractions) > 1:
        combined_text = _merge_source_texts(extractions)
        combined_metadata = _merge_metadata(extractions)

    if not combined_text:
        result.errors.append("No text content extracted from any source")
        _cleanup_all(result.temp_dirs)
        return result

    # Evaluate content type
    total_frames = sum(e.frames.count if e.frames else 0 for e in extractions)
    verdict = _retry_stage("evaluate", lambda: evaluate_content(combined_text, total_frames))

    if verdict == ContentVerdict.REJECT:
        result.errors.append("Content rejected - insufficient process information")
        _cleanup_all(result.temp_dirs)
        return result

    result.discovery_mode = (verdict == ContentVerdict.DISCOVERY)

    # Dedup check
    installed_skills = scan_installed_skills()
    dedup_result = check_duplicates(
        {"name": "", "description": combined_text[:200], "technologies": []},
        installed_skills,
    )
    result.dedup_recommendation = dedup_result["recommendation"].value
    if dedup_result["recommendation"] == DedupRecommendation.NEITHER:
        result.warnings.append(
            f"Existing skill covers this: {dedup_result.get('matching_skill', 'unknown')}"
        )

    # Freshness check
    publish_date = combined_metadata.get("publish_date", "")
    freshness_warning = check_freshness(publish_date)
    if freshness_warning:
        result.warnings.append(freshness_warning)

    # Steps 9-10: Brainstorm + spec (handled by Claude at invocation time)
    # Steps 11-13: RED/GREEN/REFACTOR (handled by Claude at invocation time)

    # Generate skill template for pipeline mode
    skill_content = _generate_skill_template(
        combined_text, combined_metadata, extractions, result.discovery_mode
    )

    # Validate
    validation = _retry_stage("validate", lambda: validate_skill_output(skill_content))
    if validation and not validation.valid:
        result.warnings.extend(validation.errors)

    # Write output
    skill_name = _derive_skill_name(combined_metadata)
    output_dir = os.path.join(os.getcwd(), skill_name)
    os.makedirs(output_dir, exist_ok=True)

    output_path = os.path.join(output_dir, "SKILL.md")
    with open(output_path, "w") as f:
        f.write(skill_content)

    # Generate diagnostic
    diagnostic_data = {
        "sources": len(extractions),
        "source_details": [
            {
                "url": e.url,
                "transcript_method": e.transcript_method,
                "frame_method": e.frame_method,
                "tier_used": e.tier_used,
                "word_count": len(e.text.split()),
                "frame_count": e.frames.count if e.frames else 0,
            }
            for e in extractions
        ],
        "total_word_count": len(combined_text.split()),
        "total_frame_count": total_frames,
        "confidence": "HIGH" if not result.discovery_mode else "MEDIUM",
    }
    diagnostic = generate_diagnostic(
        "multi-source" if len(extractions) > 1 else extractions[0].transcript_method,
        diagnostic_data,
        validation or ValidationResult(valid=True),
        result.discovery_mode,
    )
    diagnostic_path = os.path.join(output_dir, "diagnostic.md")
    with open(diagnostic_path, "w") as f:
        f.write(diagnostic)

    result.success = True
    result.output_path = output_path
    result.diagnostic_path = diagnostic_path
    result.skill_content = skill_content

    # Step 14: Cleanup
    _cleanup_all(result.temp_dirs)

    return result


def _extract_source(source: str) -> Optional[SourceExtraction]:
    """Extract content from a single source using type-appropriate strategy."""
    input_type = _retry_stage("detect", lambda: detect_input_type(source))
    if input_type is None or input_type == InputType.INSUFFICIENT:
        return None

    if input_type == InputType.SOCIAL_CLIP and is_x_status_url(source):
        x_extraction = _extract_x_status_source(source)
        if x_extraction:
            return x_extraction
        return _extract_video_source(source)
    if input_type in (InputType.YOUTUBE, InputType.SOCIAL_CLIP):
        return _extract_video_source(source)
    elif input_type == InputType.WEBSITE:
        return _extract_web_source(source)
    elif input_type == InputType.PDF:
        return _extract_pdf_source(source)
    elif input_type == InputType.LOCAL_VIDEO:
        return _extract_video_source(source)
    return None


def _extract_video_source(source: str) -> Optional[SourceExtraction]:
    """Extract video content using 3-tier fallback."""
    temp_dir = tempfile.mkdtemp(prefix="ats-", dir="/tmp")
    extraction = extract_video_full(source, temp_dir)

    return SourceExtraction(
        url=source,
        text=extraction.transcript.text if extraction.transcript else "",
        metadata=extraction.metadata,
        frames=extraction.frames,
        transcript_method=extraction.transcript.method if extraction.transcript else "none",
        frame_method=extraction.frames.method if extraction.frames else "none",
        tier_used=extraction.tier_used,
        temp_dir=temp_dir,
    )


def _extract_web_source(source: str) -> Optional[SourceExtraction]:
    """Extract website content."""
    web = extract_web_content(source)
    if not web:
        return None
    return SourceExtraction(
        url=source,
        text=web.text,
        metadata=web.metadata,
        transcript_method="web-html",
    )


def _extract_x_status_source(source: str) -> Optional[SourceExtraction]:
    """Extract X status content through Xquik when configured."""
    x_status = extract_x_status_content(source)
    if not x_status:
        return None
    return SourceExtraction(
        url=source,
        text=x_status.text,
        metadata=x_status.metadata,
        transcript_method="xquik-tweet",
    )


def _extract_pdf_source(source: str) -> Optional[SourceExtraction]:
    """Extract PDF content."""
    pdf = extract_pdf_content(source)
    if not pdf:
        return None
    return SourceExtraction(
        url=source,
        text=pdf.text,
        metadata=pdf.metadata,
        transcript_method="pdf-text",
    )


def _merge_source_texts(extractions: list) -> str:
    """Merge text from multiple sources with source markers."""
    parts = []
    for i, e in enumerate(extractions, 1):
        title = e.metadata.get("title", e.url)
        parts.append(f"--- SOURCE {i}: {title} ---\n\n{e.text}")
    return "\n\n".join(parts)


def _merge_metadata(extractions: list) -> dict:
    """Merge metadata from multiple sources. Primary source takes precedence."""
    primary = extractions[0].metadata.copy()
    primary["sources"] = [
        {"url": e.url, "title": e.metadata.get("title", ""), "author": e.metadata.get("author", "")}
        for e in extractions
    ]
    return primary


def _retry_stage(stage_name: str, fn, max_retries: int = MAX_RETRIES):
    """Run a stage with circuit breaker - max_retries attempts."""
    for attempt in range(max_retries):
        try:
            result = fn()
            if result is not None:
                return result
        except Exception:
            if attempt == max_retries - 1:
                return None
    return None


def _derive_skill_name(metadata: dict) -> str:
    """Derive a kebab-case skill name from metadata."""
    title = metadata.get("title", "untitled-skill")
    name = title.lower().strip()
    name = "".join(c if c.isalnum() or c == " " else "" for c in name)
    name = "-".join(name.split())
    return name[:50] or "untitled-skill"


def _generate_skill_template(
    text: str, metadata: dict, extractions: list, discovery_mode: bool
) -> str:
    """Generate a skill template. In practice, Claude generates the real skill
    during invocation using the parsing prompts. This is the pipeline-mode fallback."""
    name = _derive_skill_name(metadata)
    title = metadata.get("title", "Untitled Skill")
    description = text[:200].replace("\n", " ").strip()
    multi_source = len(extractions) > 1
    total_frames = sum(e.frames.count if e.frames else 0 for e in extractions)

    source_section = ""
    if multi_source:
        source_lines = []
        for i, e in enumerate(extractions, 1):
            t = e.metadata.get("title", e.url)
            a = e.metadata.get("author", "Unknown")
            d = e.metadata.get("publish_date", "Unknown")
            source_lines.append(f"- **Source {i}:** {t} by {a} - {d}")
        source_section = "\n".join(source_lines)
    else:
        e = extractions[0]
        source_section = (
            f"- **Title:** {e.metadata.get('title', 'Unknown')}\n"
            f"- **Author:** {e.metadata.get('author', 'Unknown')}\n"
            f"- **Date:** {e.metadata.get('publish_date', 'Unknown')}"
        )

    tier_note = ""
    for e in extractions:
        if e.tier_used == 3:
            tier_note = "\n> **Note:** This skill was generated from transcript only. ~30-40% of visual content may be missing.\n"
            break

    template = f"""---
name: {name}
description: {description}
---

# {title}
{tier_note}
## Overview
{text[:300].strip()}

## When to Use
- When you need to follow this workflow

## Prerequisites
- Required tools and setup

## Workflow
1. Follow the extracted steps
2. Verify each step completes

## Gotchas
- Check for version-specific instructions

## Verification
- Verify the workflow completes as expected

## Source
{source_section}
- **Frames analyzed:** {total_frames}
- **Confidence:** {'MEDIUM' if discovery_mode else 'HIGH'}
"""
    return template


def _cleanup_all(temp_dirs: list):
    """Delete all temp directories created during extraction."""
    for d in temp_dirs:
        if d:
            cleanup_temp_files(d)


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python scripts/pipeline.py <URL> [URL2 ...] [--guided]")
        sys.exit(1)

    mode = "guided" if "--guided" in sys.argv else "autonomous"
    urls = [a for a in sys.argv[1:] if not a.startswith("--")]

    result = run_pipeline(urls, mode=mode)
    if result.success:
        print(f"Output: {result.output_path}")
        print(f"Sources processed: {result.sources_processed}")
        if result.warnings:
            for w in result.warnings:
                print(f"Warning: {w}")
    else:
        print(f"Failed: {'; '.join(result.errors)}")
        sys.exit(1)
