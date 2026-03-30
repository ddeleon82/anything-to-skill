---
name: anything-to-skill
description: Converts YouTube videos, websites, PDFs, and social media clips into executable SKILL.md files. Use when user shares a URL, file path, or content source and wants to turn the demonstrated workflow into a reusable agent skill. Supports autonomous and guided modes with visual frame analysis. Do NOT use for video summarization, content repurposing, or code extraction.
---

# anything-to-skill

Convert any content source into a working agent skill.

## How It Works

1. **Detect** input type (YouTube, website, PDF, social clip, local video)
2. **Extract** text content + visual frames (video sources)
3. **Ask** user: autonomous mode or guided mode?
4. **Check** for duplicate skills in installed library
5. **Check** source freshness (warn if > 12 months old)
6. **Parse** extracted content into workflow steps
7. **Validate** output against Anthropic skill spec
8. **Write** skill folder to current directory

## Running the Pipeline

```bash
python scripts/pipeline.py "[URL or file path]"
```

First run: execute `scripts/check_deps.sh` to verify dependencies.

## Mode Selection

Before parsing, ask the user:
- **Autonomous** — generate skill without interruption, review after
- **Guided** — show extracted content, ask what to focus on, then generate

## Discovery Mode

Triggers automatically when source lacks full process content. Infers probable workflow, tags steps as `[demonstrated]` or `[inferred]`, assigns confidence scores. See `references/extraction-strategies.md` for detection criteria.

## Deduplication

Scans installed skills before generating. Recommends: update existing, write new, neither, or both. See `references/output-format.md` for recommendation logic.

## Self-Debugging

Each pipeline stage validates its output. 3 failures at any stage = stop and surface error. Every run produces `diagnostic.md`. See `references/extraction-strategies.md` for stage gates and red flags.
