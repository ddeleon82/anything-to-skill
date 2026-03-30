import re
from enum import Enum
from typing import Optional


class ContentVerdict(Enum):
    PASS = "pass"
    DISCOVERY = "discovery"
    REJECT = "reject"


PROCESS_VERBS = [
    "install", "create", "configure", "run", "deploy", "click", "open",
    "set up", "add", "build", "import", "define", "write", "execute",
    "type", "select", "enable", "disable", "connect", "initialize",
]

OUTCOME_VERBS = [
    "look", "see", "here's", "check out", "notice", "observe", "watch",
    "result", "output", "done", "finished", "complete", "final", "voila",
]

# Tech stack keyword map: keyword -> canonical name
TECH_STACK_MAP = {
    "react": "React",
    "next.js": "Next.js",
    "nextjs": "Next.js",
    "vue": "Vue",
    "angular": "Angular",
    "svelte": "Svelte",
    "vercel": "Vercel",
    "netlify": "Netlify",
    "supabase": "Supabase",
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "mysql": "MySQL",
    "mongodb": "MongoDB",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "aws": "AWS",
    "gcp": "GCP",
    "azure": "Azure",
    "python": "Python",
    "node.js": "Node.js",
    "nodejs": "Node.js",
    "typescript": "TypeScript",
    "javascript": "JavaScript",
    "fastapi": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "express": "Express",
    "tailwind": "Tailwind CSS",
    "prisma": "Prisma",
    "graphql": "GraphQL",
    "redis": "Redis",
    "nginx": "Nginx",
    "terraform": "Terraform",
}

# Generic setup steps per technology
TECH_STEPS = {
    "React": [
        ("Set up a new React project", "[inferred]", "MEDIUM"),
        ("Install React dependencies", "[inferred]", "MEDIUM"),
        ("Create component structure", "[inferred]", "LOW"),
    ],
    "Next.js": [
        ("Initialize a Next.js project with create-next-app", "[inferred]", "HIGH"),
        ("Configure pages and routing", "[inferred]", "MEDIUM"),
        ("Set up environment variables", "[inferred]", "MEDIUM"),
    ],
    "Vercel": [
        ("Connect repository to Vercel", "[inferred]", "HIGH"),
        ("Configure build settings", "[inferred]", "MEDIUM"),
        ("Deploy to Vercel", "[inferred]", "HIGH"),
    ],
    "Supabase": [
        ("Create a Supabase project", "[inferred]", "HIGH"),
        ("Define database schema and tables", "[inferred]", "MEDIUM"),
        ("Configure Supabase client in application", "[inferred]", "MEDIUM"),
    ],
    "PostgreSQL": [
        ("Install and start PostgreSQL", "[inferred]", "HIGH"),
        ("Create database and user", "[inferred]", "HIGH"),
        ("Run migrations or schema setup", "[inferred]", "MEDIUM"),
    ],
    "Docker": [
        ("Write a Dockerfile for the application", "[inferred]", "HIGH"),
        ("Build the Docker image", "[inferred]", "HIGH"),
        ("Run the container", "[inferred]", "HIGH"),
    ],
    "AWS": [
        ("Configure AWS credentials and CLI", "[inferred]", "HIGH"),
        ("Provision required AWS resources", "[inferred]", "MEDIUM"),
        ("Deploy application to AWS", "[inferred]", "MEDIUM"),
    ],
    "Python": [
        ("Create a virtual environment", "[inferred]", "HIGH"),
        ("Install Python dependencies via pip", "[inferred]", "HIGH"),
        ("Write and run the main script", "[inferred]", "MEDIUM"),
    ],
    "Node.js": [
        ("Initialize Node.js project with npm init", "[inferred]", "HIGH"),
        ("Install required npm packages", "[inferred]", "HIGH"),
        ("Configure and run the Node.js application", "[inferred]", "MEDIUM"),
    ],
    "FastAPI": [
        ("Install FastAPI and uvicorn", "[inferred]", "HIGH"),
        ("Define API routes and models", "[inferred]", "MEDIUM"),
        ("Run the FastAPI server", "[inferred]", "HIGH"),
    ],
    "Django": [
        ("Create Django project and app", "[inferred]", "HIGH"),
        ("Configure settings and database", "[inferred]", "MEDIUM"),
        ("Run migrations and start server", "[inferred]", "HIGH"),
    ],
}

DEFAULT_STEPS = [
    ("Set up project environment", "[inferred]", "LOW"),
    ("Install required dependencies", "[inferred]", "LOW"),
    ("Configure the application", "[inferred]", "LOW"),
    ("Test the setup", "[inferred]", "LOW"),
    ("Deploy or run the final result", "[inferred]", "LOW"),
]


def _count_verb_matches(text: str, verbs: list[str]) -> int:
    text_lower = text.lower()
    count = 0
    for verb in verbs:
        # Use word boundary matching; multi-word phrases matched as substring
        if " " in verb:
            count += len(re.findall(re.escape(verb), text_lower))
        else:
            count += len(re.findall(r"\b" + re.escape(verb) + r"\b", text_lower))
    return count


def evaluate_content(text: str, frame_count: int = 0) -> ContentVerdict:
    words = text.split()
    if len(words) < 10:
        return ContentVerdict.REJECT

    process_count = _count_verb_matches(text, PROCESS_VERBS)
    outcome_count = _count_verb_matches(text, OUTCOME_VERBS)

    # Outcome-heavy check first: lots of outcome language signals Discovery Mode
    if outcome_count > process_count * 2:
        return ContentVerdict.DISCOVERY

    if process_count == 0:
        return ContentVerdict.REJECT

    if process_count < 3:
        return ContentVerdict.DISCOVERY

    return ContentVerdict.PASS


def _detect_tech_stack(text: str) -> list[str]:
    text_lower = text.lower()
    found = {}
    for keyword, canonical in TECH_STACK_MAP.items():
        if keyword in text_lower and canonical not in found.values():
            found[keyword] = canonical
    return list(found.values())


def _infer_end_state(text: str, tech_stack: list[str]) -> str:
    # Look for outcome sentences containing "result", "built", "deployed", "final", "done"
    sentences = re.split(r"[.!?]", text)
    outcome_keywords = ["result", "built", "deployed", "final", "done", "finished", "complete", "running"]
    for sentence in sentences:
        if any(kw in sentence.lower() for kw in outcome_keywords):
            return sentence.strip()
    if tech_stack:
        return f"Working application using {', '.join(tech_stack[:3])}"
    return "Completed workflow based on available content"


def _tag_step(step_text: str, text: str) -> str:
    """Return [demonstrated] if any key action word from the step appears in the source text."""
    action_words = [w.lower() for w in step_text.split() if len(w) > 4]
    text_lower = text.lower()
    if any(word in text_lower for word in action_words):
        return "[demonstrated]"
    return "[inferred]"


def infer_workflow(
    text: str,
    frames=None,
    tech_stack: Optional[list[str]] = None,
) -> dict:
    detected_stack = tech_stack if tech_stack else _detect_tech_stack(text)
    end_state = _infer_end_state(text, detected_stack)

    # Collect steps from known tech
    raw_steps: list[tuple[str, str, str]] = []
    seen_techs = set()
    for tech in detected_stack:
        if tech in TECH_STEPS and tech not in seen_techs:
            raw_steps.extend(TECH_STEPS[tech])
            seen_techs.add(tech)

    if not raw_steps:
        raw_steps = DEFAULT_STEPS

    # De-duplicate while preserving order
    seen_texts: set[str] = set()
    unique_steps: list[tuple[str, str, str]] = []
    for step in raw_steps:
        if step[0] not in seen_texts:
            seen_texts.add(step[0])
            unique_steps.append(step)

    # Reassign tags based on whether the action appears in source text
    steps = []
    for step_text, _default_tag, confidence in unique_steps:
        tag = _tag_step(step_text, text)
        steps.append({"text": step_text, "tag": tag, "confidence": confidence})

    return {
        "end_state": end_state,
        "tech_stack": detected_stack,
        "steps": steps,
    }
