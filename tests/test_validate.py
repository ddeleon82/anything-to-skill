import pytest
from scripts.validate import (
    validate_skill_output,
    validate_frontmatter,
    validate_sections,
    ValidationResult,
)

VALID_SKILL = """---
name: deploy-to-vercel
description: Deploy Next.js apps to Vercel. Use when setting up Vercel deployment.
---

# Deploy to Vercel

## Overview
Automated deployment workflow for Next.js applications on Vercel.

## When to Use
- Setting up a new Vercel project
- Automating deployment from GitHub

## Prerequisites
- Node.js 18+
- Vercel CLI
- GitHub account

## Workflow
1. Install Vercel CLI
2. Link project to Vercel
3. Configure environment variables
4. Deploy

## Gotchas
- Environment variables must be set before first deploy

## Verification
- Run `vercel --prod` and check deployment URL

## Source
- URL: https://youtube.com/watch?v=example
- Generated: 2026-03-29
- Confidence: HIGH
"""


class TestValidateFrontmatter:
    def test_valid_frontmatter(self):
        result = validate_frontmatter("deploy-to-vercel", "Deploy Next.js apps. Use when deploying.")
        assert result.valid is True

    def test_name_with_spaces(self):
        result = validate_frontmatter("Deploy To Vercel", "description")
        assert result.valid is False
        assert "kebab-case" in result.errors[0]

    def test_name_with_underscores(self):
        result = validate_frontmatter("deploy_to_vercel", "description")
        assert result.valid is False

    def test_empty_description(self):
        result = validate_frontmatter("valid-name", "")
        assert result.valid is False

    def test_description_too_long(self):
        result = validate_frontmatter("valid-name", "x" * 1025)
        assert result.valid is False
        assert "1024" in result.errors[0]


class TestValidateSections:
    def test_all_sections_present(self):
        result = validate_sections(VALID_SKILL)
        assert result.valid is True

    def test_missing_workflow_section(self):
        broken = VALID_SKILL.replace("## Workflow", "## Steps")
        result = validate_sections(broken)
        assert result.valid is False
        assert any("Workflow" in e for e in result.errors)


class TestValidateSkillOutput:
    def test_valid_skill_passes(self):
        result = validate_skill_output(VALID_SKILL)
        assert result.valid is True
        assert len(result.errors) == 0

    def test_invalid_skill_returns_errors(self):
        result = validate_skill_output("just some random text")
        assert result.valid is False
        assert len(result.errors) > 0
