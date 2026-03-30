"""Pipeline orchestrator — wires all stages with circuit breaker."""
import os
import tempfile
from dataclasses import dataclass, field
from typing import Optional

from scripts.router import detect_input_type, InputType
from scripts.extract_video import (
    extract_transcript, extract_frames, extract_metadata_yt_dlp,
    align_frames_to_transcript, TranscriptResult, FrameResult,
)
from scripts.extract_web import extract_web_content
from scripts.extract_pdf import extract_pdf_content
from scripts.evaluate import evaluate_content, infer_workflow, ContentVerdict
from scripts.dedup import scan_installed_skills, check_duplicates, DedupRecommendation
from scripts.freshness import check_freshness
from scripts.validate import validate_skill_output, generate_diagnostic, ValidationResult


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


MAX_RETRIES = 3


def run_pipeline(source: str, mode: str = "autonomous") -> PipelineResult:
    """Run the full extraction-to-skill pipeline.

    Args:
        source: URL or file path
        mode: "autonomous" or "guided"

    Returns:
        PipelineResult with success status and output paths
    """
    result = PipelineResult(success=False)

    # Stage 1: Detect input type
    input_type = _retry_stage("detect", lambda: detect_input_type(source))
    if input_type is None or input_type == InputType.INSUFFICIENT:
        result.errors.append(f"Could not determine input type for: {source}")
        return result

    # Stage 2: Extract content
    extraction = _retry_stage("extract", lambda: _extract(source, input_type))
    if extraction is None:
        result.errors.append(f"Extraction failed for {input_type.value} source")
        return result

    text = extraction.get("text", "")
    metadata = extraction.get("metadata", {})
    frames = extraction.get("frames")

    if not text:
        result.errors.append("No text content extracted")
        return result

    # Stage 3: Evaluate content
    frame_count = frames.count if frames else 0
    verdict = _retry_stage("evaluate", lambda: evaluate_content(text, frame_count))

    if verdict == ContentVerdict.REJECT:
        result.errors.append("Content rejected — insufficient process information")
        return result

    result.discovery_mode = (verdict == ContentVerdict.DISCOVERY)

    # Stage 4: Dedup check
    installed_skills = scan_installed_skills()
    dedup_result = check_duplicates(
        {"name": "", "description": text[:200], "technologies": []},
        installed_skills,
    )
    result.dedup_recommendation = dedup_result["recommendation"].value
    if dedup_result["recommendation"] == DedupRecommendation.NEITHER:
        result.warnings.append(f"Existing skill covers this: {dedup_result.get('matching_skill', 'unknown')}")

    # Stage 5: Freshness check
    publish_date = metadata.get("publish_date", "")
    freshness_warning = check_freshness(publish_date)
    if freshness_warning:
        result.warnings.append(freshness_warning)

    # Stage 6: Parse (placeholder — actual Claude parsing happens in parse.py, Task 13)
    # For now, generate a template skill from extracted content
    skill_content = _generate_skill_template(text, metadata, result.discovery_mode)

    # Stage 7: Validate
    validation = _retry_stage("validate", lambda: validate_skill_output(skill_content))
    if validation and not validation.valid:
        result.warnings.extend(validation.errors)

    # Stage 8: Write output
    skill_name = _derive_skill_name(metadata)
    output_dir = os.path.join(os.getcwd(), skill_name)
    os.makedirs(output_dir, exist_ok=True)

    output_path = os.path.join(output_dir, "SKILL.md")
    with open(output_path, "w") as f:
        f.write(skill_content)

    # Generate diagnostic
    diagnostic_data = {
        "transcript_method": extraction.get("transcript_method", "N/A"),
        "transcript_quality": "good" if len(text.split()) > 200 else "sparse",
        "word_count": len(text.split()),
        "frame_count": frame_count,
        "fallbacks": "None",
        "confidence": "HIGH" if not result.discovery_mode else "MEDIUM",
    }
    diagnostic = generate_diagnostic(
        input_type.value, diagnostic_data,
        validation or ValidationResult(valid=True), result.discovery_mode,
    )
    diagnostic_path = os.path.join(output_dir, "diagnostic.md")
    with open(diagnostic_path, "w") as f:
        f.write(diagnostic)

    result.success = True
    result.output_path = output_path
    result.diagnostic_path = diagnostic_path
    result.skill_content = skill_content
    return result


def _extract(source: str, input_type: InputType) -> Optional[dict]:
    """Route extraction based on input type."""
    if input_type in (InputType.YOUTUBE, InputType.SOCIAL_CLIP):
        transcript = extract_transcript(source)
        metadata = extract_metadata_yt_dlp(source)
        frames = None
        with tempfile.TemporaryDirectory() as tmpdir:
            frames = extract_frames(source, tmpdir)
        return {
            "text": transcript.text if transcript else "",
            "metadata": metadata,
            "frames": frames,
            "transcript_method": transcript.method if transcript else "none",
        }
    elif input_type == InputType.WEBSITE:
        web = extract_web_content(source)
        if web:
            return {"text": web.text, "metadata": web.metadata}
        return None
    elif input_type == InputType.PDF:
        pdf = extract_pdf_content(source)
        if pdf:
            return {"text": pdf.text, "metadata": pdf.metadata}
        return None
    return None


def _retry_stage(stage_name: str, fn, max_retries: int = MAX_RETRIES):
    """Run a stage with circuit breaker — max_retries attempts."""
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
    # Convert to kebab-case
    name = title.lower().strip()
    name = "".join(c if c.isalnum() or c == " " else "" for c in name)
    name = "-".join(name.split())
    return name[:50] or "untitled-skill"


def _generate_skill_template(text: str, metadata: dict, discovery_mode: bool) -> str:
    """Generate a basic skill template (placeholder until parse.py is integrated)."""
    name = _derive_skill_name(metadata)
    title = metadata.get("title", "Untitled Skill")
    description = text[:200].replace("\n", " ").strip()

    template = f"""---
name: {name}
description: {description}
---

# {title}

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
- Title: {title}
- Author: {metadata.get('author', 'Unknown')}
- Date: {metadata.get('publish_date', 'Unknown')}
- Confidence: {'MEDIUM' if discovery_mode else 'HIGH'}
"""
    return template


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python scripts/pipeline.py <URL or file path> [--guided]")
        sys.exit(1)
    source = sys.argv[1]
    mode = "guided" if "--guided" in sys.argv else "autonomous"
    result = run_pipeline(source, mode=mode)
    if result.success:
        print(f"Output: {result.output_path}")
        if result.warnings:
            for w in result.warnings:
                print(f"Warning: {w}")
    else:
        print(f"Failed: {'; '.join(result.errors)}")
        sys.exit(1)
