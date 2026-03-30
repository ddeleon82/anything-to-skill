# Output Format

Specification for all files written by `anything-to-skill`: generated skill documents, Discovery Mode variants, multi-source output, deduplication logic, freshness detection, and output location.

---

## Generated Skill Format

Each skill is a single `SKILL.md` file with frontmatter and body.

### Frontmatter

```yaml
---
name: kebab-case-skill-name
description: "WHAT this skill does and WHEN to use it. Do NOT use for [anti-patterns]."
source: https://...
extracted: YYYY-MM-DD
source_age: "~N months"
---
```

**name** — kebab-case, derived from the skill title. Spaces become hyphens, special characters removed, all lowercase.

**description** — single sentence: WHAT + WHEN + DO NOT USE FOR. Pattern: `"[Action] when [trigger]. Do NOT use for [anti-patterns]."` Under 1024 chars.

**source** — original URL(s). For multi-source skills, comma-separated list.

**extracted** — ISO 8601 date the skill was generated.

**source_age** — human-readable age of the source at extraction time. `"unknown age"` when no date can be parsed.

---

### Body Sections (7 Required)

Every generated skill must include all seven sections in this order:

```markdown
## Overview
One paragraph. What the skill covers, what you'll have at the end.

## When to Use
Bullet list of situations, triggers, or conditions.

## Prerequisites
Bullet list: tools, accounts, prior knowledge, system state.

## Workflow
Numbered steps. Each step is a discrete action.

## Gotchas
Known failure modes, edge cases, common mistakes. "None identified." if empty.

## Verification
How to confirm the skill was applied successfully.

## Source
- **URL:** [source URL or file path]
- **Title:** [source title]
- **Date:** [source publication date or "unknown"]
- **Extracted:** [extraction date]
```

Sections may not be reordered or omitted.

---

## Multi-Source Skills

When a skill is synthesized from multiple sources, the output format changes slightly:

### Frontmatter

```yaml
---
name: kebab-case-skill-name
description: "WHAT + WHEN + DO NOT USE FOR"
sources:
  - url: https://first-source
    title: "First Source Title"
    author: "Author Name"
  - url: https://second-source
    title: "Second Source Title"
    author: "Author Name"
extracted: YYYY-MM-DD
---
```

### Source Section

```markdown
## Source
- **Source 1:** [Title](URL) by [Author] — [date]
- **Source 2:** [Title](URL) by [Author] — [date]
- **Extracted:** [extraction date]
- **Synthesis notes:** [brief description of what each source contributed]
```

### Attribution in Workflow

When a technique comes from a specific source, note it inline:

```markdown
3. Use the intelligence pipeline to extract audience data (Source 1 technique)
4. Apply canvas-based scroll scrubbing for the hero section (Source 2 technique)
```

---

## Discovery Mode Output

When `ContentVerdict.DISCOVERY` is set, the Workflow section changes format.

### Step Tags

- `[demonstrated]` — source explicitly showed or described this step
- `[inferred]` — step not shown but logically required

### Confidence Levels

| Level | Meaning |
|---|---|
| HIGH | Clearly demonstrated with visible or stated actions |
| MEDIUM | Mentioned but not shown in detail |
| LOW | Inferred from context; not directly evidenced |

### Discovery Mode Workflow Example

```markdown
## Workflow

> **Discovery Mode:** Steps marked [inferred] were not explicitly shown. Verify before use.

1. [demonstrated] [HIGH] Preheat oven to 450°F with Dutch oven inside for 30 minutes.
2. [inferred] [MEDIUM] Score the top of the dough with a razor or sharp knife.
3. [demonstrated] [HIGH] Transfer dough to hot Dutch oven, bake covered 20 minutes.
4. [inferred] [LOW] Cool on a wire rack for at least 1 hour before slicing.
```

---

## Deduplication Logic

Before writing, scan for existing skills covering the same ground.

### Scan Paths

Checked in order:

1. `~/.claude/skills/` (Claude Code user skills)
2. `.claude/skills/` (project-level skills, relative to CWD)

Additional paths can be added in config. Non-existent paths are skipped silently.

### Similarity Check

For each existing `SKILL.md`, extract keywords from name and description, compute **Jaccard similarity**:

```
Jaccard(A, B) = |A ∩ B| / |A ∪ B|
```

Keywords: lowercased, stop words removed, stemming applied.

**Threshold: 0.4** — above this = potential duplicate.

### Recommendations

| Recommendation | Condition | Action |
|---|---|---|
| `WRITE_NEW` | No similar skill found | Write normally |
| `UPDATE_EXISTING` | Similar skill found; incoming is newer | Overwrite; preserve original source |
| `NEITHER` | Similar skill found; existing is newer or same age | Don't write; log in diagnostic |
| `BOTH` | Similar but meaningfully different sub-topics | Write both; `--variant` suffix on new |

---

## Freshness Detection

**Threshold: 12 months.** Sources older than 12 months get a staleness note in Overview:

> _Source is approximately [N] months/years old. Verify steps against current documentation._

### Date Parsing (attempted in order)

1. ISO 8601: `YYYY-MM-DD`, `YYYY-MM-DDTHH:MM:SSZ`
2. US long: `Month DD, YYYY`
3. US short: `MM/DD/YYYY`, `M/D/YY`
4. EU: `DD Month YYYY`
5. Relative: `N days/months/years ago` → converted to absolute using extraction date

No date found → `source_age: "unknown age"` with note:

> _Source publication date could not be determined. Treat as potentially outdated._

---

## Output Location

Skills are written to the **current working directory**.

### Directory Structure

```
<cwd>/
  <skill-name>/
    SKILL.md
    diagnostic.md
```

Skill name directory uses the same kebab-case value as frontmatter `name`.

**diagnostic.md** — always written. Contains:
- Source URL(s)
- Extraction tier used (which fallback, if any)
- ContentVerdict and Discovery Mode status
- Frame count and extraction method
- Transcript method and word count
- Red flags detected
- Deduplication recommendation
- Multi-source comparison notes (if applicable)
- Stage failures or retries
- Cleanup confirmation (temp files deleted)
- Timestamps for each stage

If the directory already exists and `UPDATE_EXISTING` is not recommended, append a timestamp suffix: `<skill-name>--2024-03-15/`.

---

## TDD Output Artifacts

The RED/GREEN/REFACTOR testing protocol produces additional artifacts:

### RED Test (baseline gap list)

```markdown
## Baseline Gaps (without skill)

1. Agent missed [specific technique] — didn't know about it
2. Agent used [wrong approach] instead of [correct approach]
3. Agent omitted [critical step]
...
```

Saved as `<skill-name>/red-test.md`. This is the acceptance criteria for the GREEN write.

### REFACTOR Test (gap verification)

```markdown
## Gap Verification (with skill)

1. ✅ [technique] — agent now uses correct approach
2. ✅ [approach] — agent applies recommended method
3. ❌ [step] — still missing, needs skill update
...
```

Saved as `<skill-name>/refactor-test.md`. Any ❌ items trigger a skill revision cycle.
