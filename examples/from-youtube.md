---
name: premium-website-builder
description: Builds premium websites using AI-generated imagery, audience intelligence pipelines, and advanced interaction patterns. Use when a client needs a high-converting website with custom visuals and data-driven copy. Do NOT use for template sites, basic landing pages, or non-commercial projects.
sources:
  - url: https://www.youtube.com/watch?v=VIDEO1
    title: "Building Premium Websites with AI Tools"
    author: "Creator 1"
  - url: https://www.youtube.com/watch?v=VIDEO2
    title: "Advanced Website Techniques with Claude Code"
    author: "Creator 2"
extracted: 2026-03-29
---

# premium-website-builder

Example of a multi-source skill generated from 2 YouTube videos.

## What This Example Shows

1. **Multi-source synthesis** — two videos on overlapping topics merged into one skill
2. **Frame analysis value** — key techniques discovered only through visual frames, not transcript
3. **TDD validation** — RED test found 9 baseline gaps, GREEN write closed all 9
4. **Tier 1 extraction** — both videos processed via download + ffmpeg (88 and 55 frames)

## Extraction Stats

| Metric | Video 1 | Video 2 |
|---|---|---|
| Duration | ~22 min | ~14 min |
| Frames extracted | 88 | 55 |
| Frame extraction time | 28 sec | ~18 sec |
| Transcript words | ~3,200 | ~2,100 |
| Tier used | 1 (ffmpeg) | 1 (ffmpeg) |
| Video file size | ~95 MB | ~52 MB |
| Frame directory size | ~16 MB | ~6.5 MB |

## What Frame Analysis Caught (Not in Transcript)

These findings would have been missed with transcript-only extraction:

1. **Higgsfield AI models** — transcript said "Hicks Field" (phonetic), frames showed actual name + 6 model options in dropdown (Nano Banana 2, Kling 3.0, Flux, Runway, SDXL, Luma)
2. **Post-generation features** — Upscale, Enhancer, Relight, Inpaint, Angles buttons visible in tool UI
3. **Exact settings** — Model: Nano Banana 2, Quality: 2K, Size: 2752x1536 visible in sidebar
4. **URLs** — `higgsfield.ai/app/shots`, `higgsfield.ai/app/link-to-video-ad` in browser bar
5. **Claude Code details** — Opus 4.6 (1M context), "Bypass permissions" toggle, Plan mode visible in IDE
6. **Performance data** — 34MB → ~280KB via WebP compression shown in terminal output

## RED Test Gaps (Baseline Without Skill)

The agent was asked to build a premium website without the skill. It missed:

1. Intelligence pipeline (audience data extraction before design)
2. Canvas-based scroll scrubbing for hero section
3. Exploding view animations for product showcases
4. Branded visual extraction from client materials
5. Assisted vs autonomous mode selection
6. Specific prompt engineering techniques for AI image generation
7. UGC video integration patterns
8. Mobile canvas fallback strategies
9. Sellable intelligence report as deliverable

## GREEN Write Result

The minimal skill addressing all 9 gaps was written. REFACTOR test confirmed all gaps closed.

## Pipeline Steps Used

```
1. Collect URLs (2 YouTube links from user)
2. Get metadata (yt-dlp --dump-json for both)
3. Download transcripts (yt-dlp --write-auto-sub for both)
4. Extract frames — Tier 1 for both:
   - Video 1: yt-dlp download (95MB) → ffmpeg fps=1/15 → 88 frames → rm video
   - Video 2: yt-dlp download (52MB) → ffmpeg fps=1/15 → 55 frames → rm video
5. Analyze transcripts (parallel subagents)
6. Analyze frames (parallel subagents — split by video)
7. Cross-reference (flagged 6 visual-only findings)
8. Multi-source merge (comparison table, synthesized strongest of each)
9. Brainstorm skill design (guided mode — user chose focus areas)
10. Write spec + review (1 revision cycle)
11. RED test (9 gaps identified)
12. GREEN write (minimal skill targeting 9 gaps)
13. REFACTOR test (all 9 gaps closed)
14. Cleanup (deleted frame dirs, VTT files from /tmp/)
```

## Temp Files Created and Cleaned

| File | Size | Cleaned |
|---|---|---|
| `/tmp/video1.mp4` | ~95 MB | Deleted after frame extraction |
| `/tmp/video2.mp4` | ~52 MB | Deleted after frame extraction |
| `/tmp/yt-frames-video1-ffmpeg/` (88 frames) | ~16 MB | Deleted after skill written |
| `/tmp/yt-frames-video2-ffmpeg/` (55 frames) | ~6.5 MB | Deleted after skill written |
| `/tmp/video1.en.vtt` | ~150 KB | Deleted after skill written |
| `/tmp/video2.en.vtt` | ~100 KB | Deleted after skill written |

## Actual Skill Output

The generated skill lives at `~/.claude/skills/premium-website-builder/SKILL.md` and is actively discoverable by Claude Code.
