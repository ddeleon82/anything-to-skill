# Extraction Strategies

How `anything-to-skill` extracts content from each supported input type, the 3-tier video fallback chain, Discovery Mode detection, stage gates, and red flags.

---

## Per-Input-Type Extraction

### YouTube / Social Clips

**3-Tier Video Extraction Fallback Chain** — attempted in order:

#### Tier 1 — Video Download + ffmpeg (DEFAULT)

The most robust approach. Downloads the video, extracts frames at fixed intervals, then deletes the video.

```bash
# 1. Download at 720p max (36-100MB typical)
yt-dlp -f "bestvideo[height<=720]+bestaudio/best[height<=720]" \
  --merge-output-format mp4 -o "/tmp/video.mp4" "URL"

# 2. Extract frames: 1 per 15 seconds, 1920px wide
ffmpeg -i /tmp/video.mp4 -vf "fps=1/15,scale=1920:-1" -q:v 2 /tmp/frames/frame-%03d.jpg

# 3. MANDATORY: Delete video file immediately after frame extraction
rm /tmp/video.mp4
```

**Performance:** 88 frames from a 22min video in 28 seconds. 100% success rate in testing.

**Metadata** is extracted separately via `yt-dlp --dump-json` (title, channel, date, duration, description, chapters).

**Transcript** is extracted separately via `yt-dlp --write-auto-sub --sub-lang en --skip-download --sub-format vtt`.

#### Tier 2 — Playwright Browser (FALLBACK)

Captures screenshots directly from the YouTube player using Playwright + Chromium.

```bash
node /tmp/yt-capture.mjs <videoId> <outputDir> <intervalSec> <startTime> <maxFrames>
```

**Known limitation:** UNRELIABLE for YouTube. The player crashes after ~12-13 rapid seeks with "Something went wrong" error. Both test videos failed identically at ~2:45 of video time. This is a YouTube player limitation, not a Playwright bug.

**When to use:** Non-YouTube sources (Vimeo, Loom, etc.) or when `yt-dlp` video download is blocked by DRM or geo-restriction.

**Requires:** Playwright + Chromium (`npx playwright install chromium`). Write the capture script fresh to `/tmp/yt-capture.mjs` each time — it's ~80 lines.

#### Tier 3 — Transcript Only (LAST RESORT)

```bash
yt-dlp --write-auto-sub --sub-lang en --skip-download --sub-format vtt -o "/tmp/transcript" "URL"
```

**Always works.** ~100-300KB files. But misses ALL visual content.

**What transcript misses (30-40% of actionable detail):**

| Category | Example |
|---|---|
| Tool UI details | Dropdown shows 6+ model options — transcript only mentioned 3 |
| Post-gen features | Upscale, Enhancer, Relight, Inpaint buttons — never spoken |
| Exact settings | Model name, quality preset, resolution — visible in sidebar, not spoken |
| URLs | Actual URLs in browser address bar — never spoken |
| Prompt text | Exact prompts visible in tool UI — paraphrased or abbreviated in speech |
| Tool/brand names | "Hicks Field" (phonetic auto-caption) vs "Higgsfield" (actual, visible in UI) |
| Features | Features shown in UI but barely explained verbally |

**Fallback chain logic:**
```
Tier 1 → success? → extract frames → delete video → proceed to analysis
    └── fail? → Tier 2 → success? → proceed to analysis
                    └── fail? → Tier 3 (transcript only, warn user)
```

### Website

1. `curl` fetches raw HTML with a standard browser user-agent.
2. Regex-based parsing extracts:
   - **Title:** `<title>` tag or `og:title` meta
   - **Date:** `<time>` tag, `article:published_time` meta, or date patterns in body
   - **Content:** strips `<script>`, `<style>`, `<nav>`, `<footer>`, `<aside>`, extracts from `<article>`, `<main>`, or `<body>` fallback
3. No headless browser. JS-required pages may produce incomplete extraction — flagged in `diagnostic.md`.

**Note:** WebFetch cannot parse YouTube pages (JS-rendered, returns raw config). Always use `yt-dlp` for YouTube content.

### PDF

1. **pdftotext** (poppler-utils) — preferred. `pdftotext -layout` preserves column and whitespace structure.
2. **strings fallback** — if `pdftotext` unavailable or returns empty (scanned PDF). Lower quality, flagged in diagnostic.

No OCR. Scanned PDFs without text layers produce poor results — surfaced as a red flag.

### Local Video

1. **Frames:** ffmpeg interval extraction (`fps=1/15`) from the file path. No download step.
2. **Transcription:** audio extracted with `ffmpeg -vn -acodec pcm_s16le` to WAV, passed to Whisper.

Supported containers: anything ffmpeg can decode (MP4, MOV, MKV, WebM, AVI, etc.).

---

## Multi-Source Extraction

When the user provides multiple URLs on the same topic:

1. Extract each source independently — use **parallel subagents** for transcript and frame analysis
2. Each subagent produces its own structured findings (methodology, tools, prompts, tips)
3. The orchestrating agent creates a **comparison table**:
   - What's shared across sources
   - What's unique to each
   - Contradictions (different tools, ordering, philosophy)
4. **Synthesize** — merge the strongest parts from each source, don't average
5. **Attribute** — note which source contributed each technique

---

## Discovery Mode Detection

Activates when source content demonstrates a result rather than teaching a replicable process.

**ContentVerdict.DISCOVERY triggers when either condition is true:**

- Outcome verbs outnumber process verbs **2:1 or greater**
- Fewer than **3 process verbs** in the entire transcript

**Outcome verbs:** finished, completed, made, built, got, achieved, ended up with, turned out, resulted in

**Process verbs:** cut, mix, apply, configure, run, type, click, set, adjust, open, select, install, enter, paste, drag, connect, press

Discovery Mode continues the pipeline but tags steps as `[demonstrated]` or `[inferred]` with per-step confidence. See `references/output-format.md` for the schema.

---

## Stage Gate Definitions

| Stage | Input | Expected Output |
|---|---|---|
| `collect` | User-provided URL(s) | Validated URL list |
| `metadata` | URL | Title, channel, date, duration |
| `transcript` | URL | VTT file → parsed text + segments |
| `frames` | URL (3-tier fallback) | Frame directory with JPGs |
| `analyze_transcript` | Text | Methodology, tools, prompts, tips |
| `analyze_frames` | Frame images | UI details, settings, URLs, names |
| `cross_reference` | Transcript + frame analyses | Merged findings, visual-only flags |
| `multi_source` | Per-source analyses (if multiple) | Comparison + synthesis |
| `brainstorm` | Merged analysis | Skill design approach |
| `spec` | Design approach | Reviewed spec document |
| `red_test` | Target scenario, no skill | Gap list |
| `green_write` | Gap list | Minimal SKILL.md |
| `refactor_test` | Target scenario, with skill | Gap verification |
| `cleanup` | Temp file paths | All temp files deleted |

**Circuit breaker:** 3 cumulative stage failures in a single run = halt and surface all failures.

Individual stage retries: stages calling external tools retry up to 2 times with exponential backoff.

---

## Red Flags

Detected during analysis. Flags don't halt the pipeline but are logged in `diagnostic.md`.

| Flag | Condition | Impact |
|---|---|---|
| Short transcript | Fewer than 50 words | Discovery Mode likely; LOW confidence |
| No process verbs | Zero process verbs found | ContentVerdict forced to DISCOVERY |
| Step jumps | Setup language → done language with no intermediate | Gap steps inserted as `[inferred]` |
| Scanned PDF | `pdftotext` zero output, `strings` fallback used | Content quality warning |
| No date found | No publication date parseable | Freshness marked "unknown age" |
| Tier 1 frame failure | Video download or ffmpeg extraction failed | Falls to Tier 2, noted in diagnostic |
| Transcript-only mode | Both Tier 1 and Tier 2 failed | 30-40% content loss warning |
| Auto-caption misspellings | Tool/brand names phonetically mangled | Cross-reference with frames to correct |

---

## Cleanup Protocol

All temp files go in `/tmp/`, never in the project directory.

| Artifact | When to Delete |
|---|---|
| Downloaded video (`/tmp/video.mp4`) | Immediately after frame extraction |
| Frame directory (`/tmp/frames/` or `/tmp/yt-frames-*`) | After analysis is complete and skill is written |
| VTT transcript files | After skill is written (small, low priority) |
| Playwright capture script (`/tmp/yt-capture.mjs`) | After use (or leave — it's small and reusable) |

---

## Known Tool Issues

| Tool | Issue | Workaround |
|---|---|---|
| WebFetch | Can't parse YouTube (JS-rendered) | Use `yt-dlp` for all YouTube content |
| WebSearch | `site:youtube.com` returns zero results | Use `yt-dlp --dump-json` for metadata |
| yt-dlp | Deno warnings during n challenge solving | Cosmetic — downloads complete successfully |
| Playwright | YouTube player crashes after ~12-13 seeks | Use Tier 1 (download + ffmpeg) instead |
| Auto-captions | Phonetic misspelling of tool names | Frame analysis catches actual names |
| Write tool | Permission prompt timeout in IDE | Retry — succeeds on second attempt |
