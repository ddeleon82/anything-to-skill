"""Skill deduplication scanner — checks for existing skills before generating new ones."""
import glob
import os
import re
from enum import Enum
from typing import Optional


class DedupRecommendation(Enum):
    WRITE_NEW = "WRITE_NEW"
    UPDATE_EXISTING = "UPDATE_EXISTING"
    NEITHER = "NEITHER"
    BOTH = "BOTH"


_SCAN_PATTERNS = [
    os.path.expanduser("~/.agents/skills/*/SKILL.md"),
    os.path.expanduser("~/.claude/plugins/marketplaces/*/skills/*/SKILL.md"),
    ".claude/skills/",
]


def _parse_skill_md(path: str) -> Optional[dict]:
    """Parse name and description from YAML frontmatter of a SKILL.md file."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
    except OSError:
        return None

    # Match YAML frontmatter block
    match = re.match(r"^---\s*\n(.*?)\n---", content, re.DOTALL)
    if not match:
        return None

    frontmatter = match.group(1)
    name = None
    description = None

    for line in frontmatter.splitlines():
        if line.startswith("name:"):
            name = line[len("name:"):].strip().strip('"').strip("'")
        elif line.startswith("description:"):
            description = line[len("description:"):].strip().strip('"').strip("'")

    if not name:
        return None

    return {"name": name, "description": description or "", "path": path}


def scan_installed_skills() -> list:
    """Scan known skill directories and return a list of installed skill dicts."""
    skills = []
    seen_paths = set()

    # Pattern 1: ~/.agents/skills/*/SKILL.md
    for path in glob.glob(_SCAN_PATTERNS[0]):
        if path not in seen_paths:
            skill = _parse_skill_md(path)
            if skill:
                skills.append(skill)
                seen_paths.add(path)

    # Pattern 2: ~/.claude/plugins/marketplaces/*/skills/*/SKILL.md
    for path in glob.glob(_SCAN_PATTERNS[1]):
        if path not in seen_paths:
            skill = _parse_skill_md(path)
            if skill:
                skills.append(skill)
                seen_paths.add(path)

    # Pattern 3: .claude/skills/ — local project directory, glob for SKILL.md files
    local_pattern = os.path.join(_SCAN_PATTERNS[2], "*/SKILL.md")
    for path in glob.glob(local_pattern):
        if path not in seen_paths:
            skill = _parse_skill_md(path)
            if skill:
                skills.append(skill)
                seen_paths.add(path)

    return skills


def _extract_keywords(text: str) -> set:
    """Extract meaningful keywords from text (lowercase, no stopwords)."""
    stopwords = {
        "a", "an", "the", "and", "or", "to", "for", "in", "on", "at", "with",
        "is", "are", "be", "by", "of", "from", "up", "as", "into", "use",
        "set", "using", "when", "this", "that", "it", "its",
    }
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if w not in stopwords and len(w) > 1}


def _keyword_overlap_ratio(a: str, b: str) -> float:
    """Return Jaccard-style overlap ratio between keyword sets of two strings."""
    kw_a = _extract_keywords(a)
    kw_b = _extract_keywords(b)
    if not kw_a or not kw_b:
        return 0.0
    intersection = kw_a & kw_b
    union = kw_a | kw_b
    return len(intersection) / len(union)


def _tech_overlap_ratio(techs_a: list, techs_b: list) -> float:
    """Return overlap ratio between two technology lists."""
    set_a = {t.lower() for t in techs_a}
    set_b = {t.lower() for t in techs_b}
    if not set_a or not set_b:
        return 0.0
    intersection = set_a & set_b
    union = set_a | set_b
    return len(intersection) / len(union)


def check_duplicates(parsed_workflow: dict, installed_skills: list) -> dict:
    """
    Compare parsed_workflow against installed_skills and return a dedup recommendation.

    Args:
        parsed_workflow: dict with keys 'name', 'description', 'technologies'
        installed_skills: list of dicts with keys 'name', 'description', 'path'

    Returns:
        dict with keys 'recommendation' (DedupRecommendation), 'reason' (str),
        'matching_skill' (str or None)
    """
    if not installed_skills:
        return {
            "recommendation": DedupRecommendation.WRITE_NEW,
            "reason": "No installed skills found.",
            "matching_skill": None,
        }

    workflow_name = parsed_workflow.get("name", "").strip().lower()
    workflow_desc = parsed_workflow.get("description", "")
    workflow_techs = parsed_workflow.get("technologies", [])

    best_match = None
    best_desc_overlap = 0.0
    best_tech_overlap = 0.0
    exact_name_match = False

    for skill in installed_skills:
        skill_name = skill.get("name", "").strip().lower()
        skill_desc = skill.get("description", "")

        # Check for exact name match
        if skill_name == workflow_name:
            exact_name_match = True
            best_match = skill
            best_desc_overlap = _keyword_overlap_ratio(workflow_desc, skill_desc)
            break

        # Compute overlaps
        desc_overlap = _keyword_overlap_ratio(workflow_desc, skill_desc)

        # Skills don't have technologies stored, so compare workflow techs against
        # skill description keywords as a proxy
        skill_desc_keywords = _extract_keywords(skill_desc)
        tech_keywords = {t.lower() for t in workflow_techs}
        if tech_keywords and skill_desc_keywords:
            tech_overlap = len(tech_keywords & skill_desc_keywords) / len(tech_keywords | skill_desc_keywords)
        else:
            tech_overlap = 0.0

        combined = max(desc_overlap, tech_overlap)
        if combined > max(best_desc_overlap, best_tech_overlap):
            best_desc_overlap = desc_overlap
            best_tech_overlap = tech_overlap
            best_match = skill

    matching_name = best_match["name"] if best_match else None

    # Decision logic
    if exact_name_match:
        return {
            "recommendation": DedupRecommendation.NEITHER,
            "reason": f"Exact name match with existing skill '{matching_name}'.",
            "matching_skill": matching_name,
        }

    if best_desc_overlap > 0.8:
        return {
            "recommendation": DedupRecommendation.NEITHER,
            "reason": f"Description keyword overlap >80% with existing skill '{matching_name}'.",
            "matching_skill": matching_name,
        }

    if best_desc_overlap > 0.5 or best_tech_overlap > 0.5:
        return {
            "recommendation": DedupRecommendation.UPDATE_EXISTING,
            "reason": f"High overlap (desc={best_desc_overlap:.0%}, tech={best_tech_overlap:.0%}) with existing skill '{matching_name}'. Consider updating it instead.",
            "matching_skill": matching_name,
        }

    if best_desc_overlap < 0.2 and best_tech_overlap < 0.2:
        return {
            "recommendation": DedupRecommendation.WRITE_NEW,
            "reason": "Low overlap with all installed skills. Safe to write new.",
            "matching_skill": None,
        }

    # 20-50% overlap zone
    return {
        "recommendation": DedupRecommendation.BOTH,
        "reason": f"Moderate overlap (desc={best_desc_overlap:.0%}, tech={best_tech_overlap:.0%}) with existing skill '{matching_name}'. Write new but note the similar skill.",
        "matching_skill": matching_name,
    }
