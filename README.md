# anything-to-skill

Turn any tutorial into a reusable agent skill. Point it at a YouTube video, website, PDF, or social clip - it extracts the workflow and writes a SKILL.md file that Claude Code can execute.

---

## Quick Start

```bash
# 1. Clone
git clone https://github.com/freedomandcoffee/anything-to-skill.git
cd anything-to-skill

# 2. Install dependencies
pip install -r requirements.txt
bash scripts/check_deps.sh

# 3. Run
python scripts/pipeline.py "https://youtube.com/watch?v=..."
```

---

## Supported Inputs

| Type | Example |
|---|---|
| YouTube | `https://youtube.com/watch?v=...` |
| Website | `https://docs.example.com/guide` |
| PDF | `/path/to/tutorial.pdf` |
| Social clip (TikTok / Instagram / X) | `https://tiktok.com/@user/video/...` |
| Local video | `/path/to/recording.mp4` |

### Optional X Status Extraction

For X status URLs, set `XQUIK_API_KEY` to let the pipeline fetch public post
text and metadata through Xquik before it falls back to the video extractor.
This is useful when a post has no downloadable clip or transcript.

See the [Xquik documentation](https://docs.xquik.com) and
[source repository](https://github.com/Xquik-dev/x-twitter-scraper).

Xquik is an independent third-party service. Not affiliated with X Corp.
"Twitter" and "X" are trademarks of X Corp.

---

## Example Usage

```bash
# YouTube tutorial
python scripts/pipeline.py "https://youtube.com/watch?v=dQw4w9WgXcQ"

# Website / docs page
python scripts/pipeline.py "https://platform.openai.com/docs/guides/fine-tuning"

# PDF
python scripts/pipeline.py "/Users/you/downloads/onboarding-guide.pdf"

# TikTok / Instagram / X clip
python scripts/pipeline.py "https://tiktok.com/@creator/video/7123456789"

# Local video file
python scripts/pipeline.py "/Users/you/screen-recordings/workflow-demo.mp4"
```

---

## Mode Selection

When the pipeline runs, it asks which mode you want:

| Mode | Behavior |
|---|---|
| **Autonomous** | Generates the skill without interruption. Review when done. |
| **Guided** | Shows extracted content first, asks what to focus on, then generates. |

You can also pass mode directly:

```bash
python scripts/pipeline.py "https://..." --mode autonomous
python scripts/pipeline.py "https://..." --mode guided
```

---

## How Generated Skills Work

Each run produces a skill folder with a `SKILL.md` file in the [Anthropic native skill format](https://docs.anthropic.com/en/docs/claude-code/skills). The skill is self-contained - it includes the trigger description, workflow steps, and any required context.

Install a generated skill by dropping its folder into your Claude Code skills directory. It becomes immediately available via `/skill-name`.

---

## Feature Highlights

**Discovery Mode** - When source content doesn't fully demonstrate a process, the pipeline infers the probable workflow. Steps are tagged `[demonstrated]` or `[inferred]` with confidence scores so you know what's solid and what's a best guess.

**Deduplication** - Before writing anything, the pipeline scans your installed skills library and checks for overlap. It recommends whether to update an existing skill, write a new one, skip entirely, or maintain both.

**Freshness Check** - Sources older than 12 months trigger a warning. Stale tutorials often have outdated steps; you'll know before the skill gets written.

**Self-Debugging** - Every pipeline stage validates its own output. Three consecutive failures at any stage stops the run and surfaces the error. Every run also produces a `diagnostic.md` for post-run inspection.

---

## Contributing

1. Fork the repo
2. Create a branch: `git checkout -b feature/your-thing`
3. Make your changes and add tests in `tests/`
4. Open a PR

Bug reports and input type requests welcome via issues.

---

## License

MIT
