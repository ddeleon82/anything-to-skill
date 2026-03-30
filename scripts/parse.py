# scripts/parse.py
"""Claude parsing module — builds prompts for workflow extraction."""
from typing import Optional


def parse_to_skill(
    text: str,
    frames: Optional[list] = None,
    metadata: Optional[dict] = None,
    discovery_mode: bool = False,
) -> str:
    """Build a Claude prompt to parse extracted content into SKILL.md format.

    Returns the prompt string that instructs Claude to generate the skill.
    When running inside Claude Code, this prompt is processed by Claude directly.
    """
    metadata = metadata or {}
    frames = frames or []

    title = metadata.get("title", "Untitled")
    author = metadata.get("author", "Unknown")
    publish_date = metadata.get("publish_date", "Unknown")
    source_url = metadata.get("url", metadata.get("path", "Unknown"))

    # Build frame context section
    frame_context = ""
    if frames:
        frame_lines = []
        for i, frame in enumerate(frames):
            nearest = frame.get("nearest_text", "")
            ts = frame.get("timestamp", 0)
            frame_lines.append(f"  Frame {i+1} (t={ts:.1f}s): {nearest}")
        frame_context = "\n".join(frame_lines)

    # Build the prompt
    mode_instructions = _get_mode_instructions(discovery_mode)

    prompt = f"""Parse the following extracted content into an Anthropic-native SKILL.md file.

## Source Information
- Title: {title}
- Author: {author}
- Published: {publish_date}
- Source: {source_url}

## Extracted Text
{text}

{f"## Visual Frame Descriptions{chr(10)}{frame_context}" if frame_context else ""}

## Instructions
{mode_instructions}

## Output Format

Generate a complete SKILL.md with this exact structure:

```
---
name: [kebab-case-name derived from title]
description: [WHAT it does + WHEN to use it, under 1024 chars]
---

# [Title]

## Overview
[1-2 sentence summary of the workflow]

## When to Use
[Bullet list of trigger conditions]

## Prerequisites
[Bullet list of required tools, accounts, versions]

## Workflow
[Numbered steps — sequential, actionable, specific]

## Gotchas
[Common mistakes, version-specific notes, non-obvious requirements]

## Verification
[How to confirm the workflow succeeded]

## Source
- Title: {title}
- Author: {author}
- Date: {publish_date}
- Source: {source_url}
- Confidence: [HIGH/MEDIUM/LOW]
```

Rules:
- Name MUST be kebab-case (lowercase, hyphens only)
- Description must say WHAT + WHEN
- Workflow steps must be numbered and actionable
- Do NOT include code dumps — focus on process steps
- Do NOT include promotional content or filler
"""
    return prompt


def _get_mode_instructions(discovery_mode: bool) -> str:
    """Return mode-specific parsing instructions."""
    if discovery_mode:
        return """DISCOVERY MODE: The source content lacks complete process information.
You must INFER probable workflow steps from the available context.

For each step:
- Tag as [demonstrated] if the source explicitly shows this step
- Tag as [inferred] if you're filling in a gap based on the technology and context
- Assign confidence: HIGH (strongly implied), MEDIUM (reasonable inference), LOW (educated guess)

Work BACKWARD from the end state visible in the content:
1. What was the end result?
2. What technology stack was used?
3. What steps are needed to go from zero to that result?
4. Which of those steps does the content actually show?
5. Fill in the gaps with inferred steps.

Mark the overall confidence based on how much was demonstrated vs inferred."""
    else:
        return """STANDARD MODE: The source contains clear, sequential process information.
Extract the workflow steps directly from the content.

Focus on:
- The exact sequence of actions taken
- Prerequisites mentioned or implied
- Common failure points or gotchas mentioned
- Verification steps shown at the end

Mark confidence as HIGH — the content directly demonstrates this workflow."""


def build_guided_summary(text: str, metadata: Optional[dict] = None) -> str:
    """Build a summary for guided mode — shows user what was captured."""
    metadata = metadata or {}
    word_count = len(text.split())
    title = metadata.get("title", "Unknown")

    return f"""## Extraction Summary

**Source:** {title}
**Words extracted:** {word_count}
**Publish date:** {metadata.get('publish_date', 'Unknown')}

### Content Preview
{text[:500]}{'...' if len(text) > 500 else ''}

### What would you like to focus on?
- Generate the full skill from all content
- Focus on a specific section or technique
- Skip certain parts of the content
"""
