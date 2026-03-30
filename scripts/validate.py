"""Output validation — checks generated SKILL.md against Anthropic spec."""
import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class ValidationResult:
    valid: bool
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)


REQUIRED_SECTIONS = [
    "Overview",
    "When to Use",
    "Prerequisites",
    "Workflow",
    "Gotchas",
    "Verification",
    "Source",
]

KEBAB_CASE_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def validate_frontmatter(name: str, description: str) -> ValidationResult:
    """Validate SKILL.md frontmatter fields."""
    errors = []

    if not name:
        errors.append("name is required")
    elif not KEBAB_CASE_RE.match(name):
        errors.append(f"name must be kebab-case (got '{name}')")

    if not description:
        errors.append("description is required")
    elif len(description) > 1024:
        errors.append(f"description must be under 1024 characters (got {len(description)})")

    return ValidationResult(valid=len(errors) == 0, errors=errors)


def validate_sections(content: str) -> ValidationResult:
    """Validate that all required sections are present."""
    errors = []
    for section in REQUIRED_SECTIONS:
        if f"## {section}" not in content:
            errors.append(f"Missing required section: ## {section}")

    return ValidationResult(valid=len(errors) == 0, errors=errors)


def validate_skill_output(content: str) -> ValidationResult:
    """Full validation of a generated SKILL.md."""
    all_errors = []
    all_warnings = []

    # Check frontmatter exists
    if not content.strip().startswith("---"):
        all_errors.append("Missing YAML frontmatter (must start with ---)")
        return ValidationResult(valid=False, errors=all_errors)

    # Parse frontmatter
    parts = content.split("---", 2)
    if len(parts) < 3:
        all_errors.append("Malformed frontmatter (missing closing ---)")
        return ValidationResult(valid=False, errors=all_errors)

    frontmatter = parts[1].strip()
    body = parts[2].strip()

    # Extract name and description
    name = ""
    description = ""
    for line in frontmatter.split("\n"):
        if line.startswith("name:"):
            name = line.split(":", 1)[1].strip()
        elif line.startswith("description:"):
            description = line.split(":", 1)[1].strip()

    # Validate frontmatter
    fm_result = validate_frontmatter(name, description)
    all_errors.extend(fm_result.errors)

    # Validate sections
    sec_result = validate_sections(body)
    all_errors.extend(sec_result.errors)

    # Check workflow has numbered steps
    if "## Workflow" in body:
        workflow_section = body.split("## Workflow")[1].split("##")[0]
        if not re.search(r"\d+\.", workflow_section):
            all_warnings.append("Workflow section has no numbered steps")

    return ValidationResult(
        valid=len(all_errors) == 0,
        errors=all_errors,
        warnings=all_warnings,
    )


def generate_diagnostic(
    source_type: str,
    extraction_data: dict,
    validation_result: ValidationResult,
    discovery_mode: bool = False,
) -> str:
    """Generate a diagnostic.md report for the run."""
    lines = [
        "## Extraction Report",
        f"- Source type: {source_type}",
        f"- Transcript method: {extraction_data.get('transcript_method', 'N/A')}",
        f"- Transcript quality: {extraction_data.get('transcript_quality', 'N/A')}",
        f"- Word count: {extraction_data.get('word_count', 0)}",
        f"- Frames extracted: {extraction_data.get('frame_count', 'N/A')}",
        f"- Fallbacks triggered: {extraction_data.get('fallbacks', 'None')}",
        f"- Parse confidence: {extraction_data.get('confidence', 'UNKNOWN')}",
        f"- Discovery Mode: {'Yes' if discovery_mode else 'No'}",
        f"- Validation: {'PASS' if validation_result.valid else 'FAIL'}",
        f"- Generated: {datetime.now().isoformat()[:19]}",
    ]

    if validation_result.errors:
        lines.append(f"- Errors: {', '.join(validation_result.errors)}")

    if validation_result.warnings:
        lines.append(f"- Warnings: {', '.join(validation_result.warnings)}")

    return "\n".join(lines)
