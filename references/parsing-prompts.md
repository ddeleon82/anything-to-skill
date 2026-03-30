# Parsing Prompt Templates

Reference documentation for the three prompt templates used by `scripts/parse.py` to convert extracted content into structured SKILL.md files.

---

## Overview

Since anything-to-skill runs inside Claude Code (not as a standalone API client), `parse_to_skill()` does not make API calls. It builds a prompt string that Claude processes directly when the skill is invoked. The function returns the prompt; Claude executes it.

---

## Template 1: Standard Parsing

**Function:** `parse_to_skill(text, frames, metadata, discovery_mode=False)`

**When to use:** Source content contains a complete, sequential process — a tutorial, walkthrough video, or step-by-step blog post where the author demonstrates the full workflow.

**What it asks Claude to do:**
- Extract workflow steps directly from the content in the order they appear
- Identify prerequisites mentioned or strongly implied
- Pull out any failure points, caveats, or gotchas the author mentions
- Identify any verification steps demonstrated at the end
- Set confidence to HIGH — the content directly demonstrates this workflow

**Prompt structure:**
```
Parse the following extracted content into an Anthropic-native SKILL.md file.

## Source Information
- Title: {title}
- Author: {author}
- Published: {publish_date}
- Source: {source_url}

## Extracted Text
{text}

## Visual Frame Descriptions        ← only included when frames are present
  Frame 1 (t=12.3s): {nearest_text}
  Frame 2 (t=45.0s): {nearest_text}
  ...

## Instructions
STANDARD MODE: The source contains clear, sequential process information.
Extract the workflow steps directly from the content.
...

## Output Format
[full SKILL.md template with frontmatter + all sections]
```

**Key rules enforced:**
- `name` must be kebab-case (lowercase, hyphens only)
- `description` must say WHAT + WHEN, under 1024 chars
- Workflow steps must be numbered and actionable
- No code dumps — focus on process steps
- No promotional content or filler

---

## Template 2: Discovery Mode Parsing

**Function:** `parse_to_skill(text, frames, metadata, discovery_mode=True)`

**When to use:** Source content shows a result or partial process but doesn't walk through every step — a short demo clip, a finished product showcase, or a blog post that skips setup entirely.

**What it asks Claude to do:**
- Work BACKWARD from the visible end state
- Identify the technology stack used
- Map out all steps needed to go from zero to that result
- Tag each step as `[demonstrated]` (explicitly shown) or `[inferred]` (gap-filling)
- Assign per-step confidence: HIGH (strongly implied), MEDIUM (reasonable inference), LOW (educated guess)
- Set overall SKILL.md confidence based on the demonstrated-to-inferred ratio

**Inference reasoning chain the prompt instructs:**
1. What was the end result?
2. What technology stack was used?
3. What steps are needed zero → result?
4. Which steps does the content actually show?
5. Fill gaps with inferred steps.

**Tagging format in Workflow section:**
```markdown
## Workflow
1. [demonstrated] Install dependencies: `npm install`
2. [inferred] Configure environment variables in `.env` (HIGH confidence — standard setup for this stack)
3. [demonstrated] Run the dev server: `npm run dev`
4. [inferred] Deploy to production host (MEDIUM confidence — implied but not shown)
```

**When the inferred-to-demonstrated ratio is high**, the overall `Confidence` field in the Source section should be set to MEDIUM or LOW.

---

## Template 3: Guided Mode Intermediate Summary

**Function:** `build_guided_summary(text, metadata)`

**When to use:** Before committing to full skill generation, the user wants to review what was extracted and direct the parsing — e.g., skip promotional sections, focus on a specific technique, or confirm the right content was captured.

**What it shows the user:**
- Source title
- Word count of extracted content
- Publish date
- A 500-character preview of the extracted text (truncated with `...` if longer)
- Three follow-up options for the user to choose from

**Output format:**
```markdown
## Extraction Summary

**Source:** {title}
**Words extracted:** {word_count}
**Publish date:** {publish_date}

### Content Preview
{first 500 chars of text}...

### What would you like to focus on?
- Generate the full skill from all content
- Focus on a specific section or technique
- Skip certain parts of the content
```

**This is not a SKILL.md** — it's a checkpoint. After the user responds, `parse_to_skill()` is called with whatever focus or exclusions they specify, using either Standard or Discovery mode depending on content completeness.

---

## Frame Context

When video frames are provided (from `extract_video.py`), the prompt includes a `## Visual Frame Descriptions` section with timestamped entries:

```
Frame 1 (t=12.3s): nearest transcript text to this frame
Frame 2 (t=45.0s): nearest transcript text to this frame
```

This helps Claude correlate visual cues (UI states, terminal output, on-screen results) with the transcript text, improving step extraction accuracy for screen-capture tutorials.

If no frames are provided, this section is omitted entirely.

---

## Confidence Levels

| Level | Meaning |
|-------|---------|
| HIGH | Content directly and completely demonstrates the workflow |
| MEDIUM | Most steps demonstrated; some reasonable inference required |
| LOW | Significant inference; content shows result but not full process |

Confidence flows through to the SKILL.md `Source` section so consumers know how much to trust the generated steps before running them.
