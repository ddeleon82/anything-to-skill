# Parsing Prompt Templates

Reference documentation for the prompt templates used by the parsing stage to convert extracted content into structured SKILL.md files.

---

## Overview

Since anything-to-skill runs inside Claude Code (not as a standalone API client), `parse_to_skill()` builds a prompt string that Claude processes directly when the skill is invoked. The function returns the prompt; Claude executes it.

---

## Template 1: Standard Parsing

**When to use:** Source content contains a complete, sequential process — a tutorial, walkthrough, or step-by-step demonstration.

**What it asks Claude to do:**
- Extract workflow steps in the order they appear
- Identify prerequisites mentioned or strongly implied
- Pull out failure points, caveats, or gotchas
- Identify verification steps demonstrated at the end
- **Cross-reference transcript findings with frame analysis** to catch visual-only details
- Correct any auto-caption misspellings using frame evidence

**Prompt structure:**
```
Parse the following extracted content into an Anthropic-native SKILL.md file.

## Source Information
- Title: {title}
- Author: {author}
- Published: {publish_date}
- Source: {source_url}

## Extracted Text (from transcript)
{text}

## Frame Analysis Findings
{frame_analysis_summary}

## Visual-Only Details (not in transcript)
{visual_only_findings}

## Instructions
STANDARD MODE: The source contains clear, sequential process information.
Extract the workflow steps directly from the content.
IMPORTANT: Frame analysis reveals details the transcript misses.
Cross-reference both sources. Visual-only findings are often the most
valuable — they contain exact settings, URLs, tool names, and UI
features that were shown but never spoken.
...

## Output Format
[full SKILL.md template with frontmatter + all sections]
```

**Key rules:**
- `name` must be kebab-case
- `description` must say WHAT + WHEN + DO NOT USE FOR, under 1024 chars
- Workflow steps must be numbered and actionable
- No code dumps — focus on process
- No promotional content or filler
- Visual-only findings must be incorporated, not discarded

---

## Template 2: Discovery Mode Parsing

**When to use:** Source shows a result but doesn't walk through every step.

**What it asks Claude to do:**
- Work BACKWARD from the visible end state
- Identify the technology stack used
- Map all steps from zero to result
- Tag each step: `[demonstrated]` or `[inferred]`
- Assign per-step confidence: HIGH, MEDIUM, LOW
- Use frame analysis to fill gaps — frames often show intermediate states the speaker skipped

**Inference chain:**
1. What was the end result?
2. What technology stack was used? (frames often reveal this more clearly than speech)
3. What steps are needed zero → result?
4. Which steps does the content actually show?
5. Fill gaps with inferred steps.

**Tagging format:**
```markdown
## Workflow
1. [demonstrated] Install dependencies: `npm install`
2. [inferred] Configure environment variables in `.env` (HIGH — standard for this stack)
3. [demonstrated] Run the dev server: `npm run dev`
4. [inferred] Deploy to production host (MEDIUM — implied but not shown)
```

---

## Template 3: Guided Mode Summary

**When to use:** User selected guided mode — show extraction results before committing to skill generation.

**Output:**
```markdown
## Extraction Summary

**Source:** {title}
**Words extracted:** {word_count}
**Frames captured:** {frame_count}
**Publish date:** {publish_date}

### Content Preview
{first 500 chars of text}...

### Key Findings from Frame Analysis
- {visual_only_finding_1}
- {visual_only_finding_2}
- ...

### What would you like to focus on?
- Generate the full skill from all content
- Focus on a specific section or technique
- Skip certain parts of the content
```

This is a checkpoint, not a SKILL.md. After user responds, `parse_to_skill()` is called with their focus/exclusions.

---

## Template 4: Multi-Source Comparison

**When to use:** Multiple sources have been analyzed independently. This template merges findings before skill generation.

**Prompt structure:**
```
You have analyzed {N} sources on the same topic. Synthesize them into
a single SKILL.md.

## Source 1: {title_1}
### Methodology
{source_1_methodology}

### Tools Used
{source_1_tools}

### Key Techniques
{source_1_techniques}

### Unique Findings (not in other sources)
{source_1_unique}

## Source 2: {title_2}
[same structure]

## Comparison
### Shared Across Sources
{shared_findings}

### Contradictions
{contradictions}

### Source-Specific Strengths
- Source 1 excels at: {strength_1}
- Source 2 excels at: {strength_2}

## Instructions
MULTI-SOURCE MODE: Synthesize the best of each source.
- DO NOT average — take the strongest version of each technique
- Flag contradictions in the Gotchas section
- Attribute source-specific techniques inline
- If one source has a technique the other lacks, include it
- If sources disagree on ordering, explain both and recommend one
```

**Key rules for multi-source:**
- Never discard a unique finding just because the other source didn't mention it
- Contradictions go in Gotchas with both perspectives
- Attribution is inline, not in footnotes
- The resulting skill should be stronger than either source alone

---

## Frame Analysis Integration

Across ALL templates, frame analysis findings are treated as **primary evidence**, not supplementary. When transcript and frames disagree:

- **Tool/brand names:** Trust frames (visual text) over transcript (phonetic auto-caption)
- **Settings/values:** Trust frames (exact UI state) over transcript (verbal approximation)
- **URLs:** Trust frames (visible in address bar) — transcript never has these
- **Feature lists:** Trust frames (visible buttons/menus) over transcript (mentioned subset)

Frame findings that have no transcript equivalent should be tagged as `[visual-only]` in the analysis and explicitly included in the skill.

---

## Confidence Levels

| Level | Meaning |
|---|---|
| HIGH | Directly and completely demonstrated |
| MEDIUM | Most steps demonstrated; some inference |
| LOW | Significant inference; shows result but not full process |

Confidence flows to the SKILL.md Source section so consumers know how much to trust the steps.
