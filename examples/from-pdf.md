---
name: build-claude-code-skill
description: Creates a new Claude Code skill from scratch including frontmatter, required sections, and validator compliance. Use when you want to package a repeatable workflow into a reusable skill file that Claude Code can invoke. Do NOT use for one-off scripts, documentation pages, or non-Claude tooling.
---

# build-claude-code-skill

Package any repeatable workflow into a compliant Claude Code SKILL.md file ready for distribution.

## Overview

This skill covers the full authoring lifecycle for a Claude Code skill: defining the trigger description, structuring the seven required sections, writing actionable workflow steps, and validating the output against the Anthropic skill spec. The resulting file can be registered in Claude Code and invoked by name.

## When to Use

- You have a multi-step workflow you perform repeatedly and want to automate via Claude
- You are packaging domain knowledge (deployment, research, outreach) into a shareable agent skill
- You need a skill file that passes the Anthropic validator without errors
- Do NOT use if the workflow is shorter than three steps or is purely conversational with no discrete actions

## Prerequisites

- Clear understanding of the workflow you are packaging (at least one successful manual run)
- The `anything-to-skill` pipeline installed, or a text editor for manual authoring
- Python 3.9+ with `scripts/validate.py` available for local validation
- A kebab-case name for the skill that is unique in your installed skill library

## Workflow

1. Identify the core trigger: write one sentence describing WHAT the skill does and WHEN to invoke it — this becomes the `description` frontmatter field.
2. Choose a kebab-case `name` that is specific enough to avoid collisions (e.g., `deploy-nextjs-to-vercel`, not `deploy`).
3. Create the file at `<skill-name>/SKILL.md` (skills live in their own directory).
4. Write the YAML frontmatter block with `name` and `description` fields between `---` delimiters.
5. Write the `## Overview` section: 2–4 sentences describing what the skill automates and what the end state looks like.
6. Write the `## When to Use` section: include positive triggers (when to use it) and at least one explicit "Do NOT use" case to prevent misapplication.
7. Write the `## Prerequisites` section: list tools, credentials, environment state, and prior knowledge required before starting the workflow.
8. Write the `## Workflow` section as a numbered list of concrete, imperative steps. Each step should be a single action. Avoid code dumps — reference commands inline if needed but focus on the process.
9. Write the `## Gotchas` section: document failure modes, common mistakes, environment edge cases, and undocumented behaviors discovered during manual runs.
10. Write the `## Verification` section: list observable outcomes that confirm the workflow succeeded. These should be checkable without re-reading the whole workflow.
11. Write the `## Source` section: cite the original source (URL, file path, or reference) the skill was derived from.
12. Run the validator: `python3 -c "from scripts.validate import validate_skill_output; ..."` and fix any reported errors before distributing.

## Gotchas

- The `name` field must be strictly kebab-case — no underscores, no uppercase, no spaces. The validator rejects anything else.
- The `description` field has a 1024-character hard limit. Keep it under 200 characters for readability in skill pickers.
- Section headers must match exactly (case-sensitive): `## When to Use`, not `## When To Use` or `## When to use`.
- Numbered workflow steps must use `1.` `2.` format — the validator checks for numeric step markers. Lettered or bullet-only lists fail the check.
- Do not embed raw code blocks as the primary content of a workflow step. The skill should describe process, not paste implementation. Code examples belong in the source documentation.
- Skills without a `## Source` section will fail validation even if all other sections are present.

## Verification

- `validate_skill_output(content)` returns `valid=True` with zero errors
- All seven required sections are present: Overview, When to Use, Prerequisites, Workflow, Gotchas, Verification, Source
- The skill can be loaded by Claude Code without parse errors
- A colleague unfamiliar with the workflow can follow the Workflow steps and reach the verified end state without asking clarifying questions

## Source

PDF: "Building Claude Code Skills — Authoring Guide" — /references/skill-authoring-guide.pdf
