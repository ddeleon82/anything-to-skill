# Output Format

Specification for all files written by `anything-to-skill`: generated skill documents, Discovery Mode variants, deduplication logic, freshness detection, and output location.

---

## Generated Skill Format

Each skill is a single `SKILL.md` file. The format has two parts: frontmatter and body.

### Frontmatter

```yaml
---
name: kebab-case-skill-name
description: "WHAT this skill does and WHEN to use it"
source: https://...
extracted: YYYY-MM-DD
source_age: "~N months"
---
```

**name** — kebab-case, derived from the skill title. Spaces become hyphens, special characters are removed, all lowercase. Example: `make-sourdough-starter`, `configure-nginx-reverse-proxy`.

**description** — single sentence combining WHAT the skill accomplishes and WHEN it's appropriate to reach for it. Follows the pattern: "How to [outcome] when [context/trigger]." Example: `"How to configure a reverse proxy in nginx when serving multiple apps on a single server."`

**source** — original URL or file path. For local files, this is the absolute path at time of extraction.

**extracted** — ISO 8601 date the skill was generated (`YYYY-MM-DD`).

**source_age** — human-readable age of the source content at time of extraction (e.g., `"~3 months"`, `"~2 years"`). See Freshness Detection below. Set to `"unknown age"` when no date can be parsed.

---

### Body Sections (7 Required)

Every generated skill must include all seven sections in this order:

```markdown
## Overview
One paragraph. What the skill covers, what you'll have at the end.

## When to Use
Bullet list of situations, triggers, or conditions that make this skill the right tool.

## Prerequisites
Bullet list of what must be true before starting: tools, accounts, prior knowledge, system state.

## Workflow
Numbered steps. Each step is a discrete action. No step should combine two independent actions.

## Gotchas
Bullet list of known failure modes, edge cases, or things that commonly go wrong. Omit if none were found in source.

## Verification
How to confirm the skill was applied successfully. Observable outputs or test commands.

## Source
- **URL:** [source URL or file path]
- **Title:** [source title]
- **Date:** [source publication date or "unknown"]
- **Extracted:** [extraction date]
```

Sections may not be reordered or omitted. If a section genuinely has no content (e.g., no gotchas were surfaced), keep the heading and write "None identified."

---

## Discovery Mode Output

When `ContentVerdict.DISCOVERY` is set, the Workflow section changes format. Steps are tagged and annotated with confidence.

### Step Tags

- `[demonstrated]` — the source explicitly showed or described this step
- `[inferred]` — the step was not shown but is logically required to get from the previous step to the next demonstrated state

### Confidence Levels

Each step carries a confidence score: `HIGH`, `MEDIUM`, or `LOW`.

| Level | Meaning |
|---|---|
| HIGH | Step was clearly demonstrated with visible or stated actions |
| MEDIUM | Step was mentioned but not shown in detail |
| LOW | Step was inferred from context; not directly evidenced in source |

### Discovery Mode Workflow Example

```markdown
## Workflow

> **Discovery Mode:** This skill was extracted from demonstration content. Steps marked [inferred] were not explicitly shown and should be verified before use.

1. [demonstrated] [HIGH] Preheat oven to 450°F with a Dutch oven inside for 30 minutes.
2. [inferred] [MEDIUM] Score the top of the dough with a razor or sharp knife.
3. [demonstrated] [HIGH] Transfer dough to the hot Dutch oven and bake covered for 20 minutes.
4. [demonstrated] [HIGH] Remove lid and bake uncovered for 20–25 minutes until deep brown.
5. [inferred] [LOW] Cool on a wire rack for at least 1 hour before slicing.
```

The discovery notice block is always rendered at the top of the Workflow section when Discovery Mode is active.

---

## Deduplication Logic

Before writing the skill file, the pipeline scans known skill directories and checks for existing skills that cover the same ground.

### Scan Paths

Checked in this order:

1. `~/.agents/skills/`
2. `~/.claude/plugins/marketplaces/`
3. `.claude/skills/` (relative to current working directory)

Additional paths can be added in config. If a path doesn't exist, it is skipped silently.

### Similarity Check

For each existing `SKILL.md` found in the scan paths, the pipeline extracts keywords from the skill name and description and computes **Jaccard similarity** against the incoming skill's keywords:

```
Jaccard(A, B) = |A ∩ B| / |A ∪ B|
```

Keywords are lowercased, stop words removed, and stemming is applied before comparison.

**Similarity threshold: 0.4** — skills scoring above this are considered potential duplicates.

### Deduplication Recommendations

The pipeline returns one of four recommendations:

| Recommendation | Condition | Action |
|---|---|---|
| `WRITE_NEW` | No similar skill found | Write the new skill normally |
| `UPDATE_EXISTING` | Similar skill found; incoming skill has newer source date | Overwrite existing skill; preserve original source field |
| `NEITHER` | Similar skill found; existing skill is newer or same age | Do not write; log in diagnostic |
| `BOTH` | Similar skill found; they cover meaningfully different sub-topics despite surface similarity | Write both; append `--variant` suffix to new skill name |

The recommendation and the matched skill path (if any) are recorded in `diagnostic.md`.

---

## Freshness Detection

The pipeline determines the age of the source content to populate `source_age` in frontmatter and inform deduplication decisions.

**Threshold: 12 months.** Skills derived from sources older than 12 months get a staleness note appended to the Overview section:

> _Source is approximately [N] months/years old. Verify steps against current documentation before use._

### Date Parsing

The following formats are attempted in order:

1. ISO 8601: `YYYY-MM-DD`, `YYYY-MM-DDTHH:MM:SSZ`
2. US long form: `Month DD, YYYY` (e.g., `January 14, 2024`)
3. US short form: `MM/DD/YYYY`, `M/D/YY`
4. EU form: `DD Month YYYY` (e.g., `14 January 2024`)
5. Relative strings: `N days ago`, `N months ago`, `N years ago` — converted to absolute date using extraction date as anchor

If no date is parsed from title, metadata, or body content, `source_age` is set to `"unknown age"` and the freshness note reads:

> _Source publication date could not be determined. Treat as potentially outdated._

---

## Output Location

Skills are written to the **current working directory** at the time `anything-to-skill` is invoked.

### Directory Structure

```
<current-working-directory>/
  <skill-name>/
    SKILL.md
    diagnostic.md
```

The skill name directory uses the same kebab-case value as the frontmatter `name` field.

**SKILL.md** — the generated skill document.

**diagnostic.md** — pipeline run log. Always written, even on success. Contains:
- Source URL/path
- Extraction method used (which fallback tier, if any)
- ContentVerdict and Discovery Mode status
- Frame count and threshold used (video sources only)
- Red flags detected
- Deduplication recommendation and matched path
- Any stage failures or retries
- Timestamps for each stage

If the skill directory already exists and `UPDATE_EXISTING` is not the recommendation, the pipeline appends a timestamp suffix to avoid overwriting: `<skill-name>--2024-03-15/`.
