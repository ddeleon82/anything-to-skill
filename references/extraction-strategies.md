# Extraction Strategies

Details on how `anything-to-skill` extracts content from each supported input type, detects Discovery Mode, enforces stage gates, and identifies red flags.

---

## Per-Input-Type Extraction

### YouTube

Three-tier fallback, attempted in order:

1. **youtube_transcript_api** — fastest path; fetches auto-generated or manually uploaded captions directly from YouTube's internal API. No media download required.
2. **yt-dlp subtitles** — if `youtube_transcript_api` fails or returns empty, `yt-dlp --write-sub --skip-download` pulls any available subtitle track (SRT or VTT format).
3. **Whisper transcription** — if no subtitles exist, the audio track is downloaded via `yt-dlp -f bestaudio` and passed to OpenAI Whisper (`base` model by default). This is the slowest path and is only triggered when the first two fail.

Frame sampling for YouTube uses ffmpeg scene detection against the downloaded video. See `references/frame-sampling.md` for threshold and resize details.

### Website

1. `curl` fetches the raw HTML with a standard browser user-agent to avoid bot blocks.
2. Regex-based parsing extracts:
   - **Title:** `<title>` tag or `og:title` meta property
   - **Date:** `<time>` tag, `article:published_time` meta, or common date patterns in the body text (`YYYY-MM-DD`, `Month DD, YYYY`, etc.)
   - **Content:** strips `<script>`, `<style>`, `<nav>`, `<footer>`, `<aside>` tags, then extracts inner text from `<article>`, `<main>`, or `<body>` as a fallback
3. No headless browser is used. If the page requires JavaScript to render content, extraction may be incomplete — this is flagged in `diagnostic.md`.

### PDF

1. **pdftotext** (poppler-utils) — preferred. Runs `pdftotext -layout` to preserve column and whitespace structure. Handles most machine-generated PDFs cleanly.
2. **strings fallback** — if `pdftotext` is unavailable or produces zero output (e.g., scanned PDF with no text layer), `strings` extracts raw printable characters. Output quality is lower; the diagnostic will note this.

No OCR is performed. Scanned PDFs without a text layer will produce poor transcripts; this is surfaced as a red flag (see below).

### Social Clips (Instagram Reels, TikTok, Twitter/X)

Same pipeline as YouTube video processing:
- `yt-dlp` handles download for all supported social platforms
- Subtitle extraction attempted first, Whisper fallback if none exist
- Frame sampling via ffmpeg scene detection

Platform-specific authentication (cookies) may be required for private or age-gated content. Pass via `--cookies-from-browser` or `--cookies` flag in the `yt-dlp` invocation.

### Local Video

1. **Frames:** ffmpeg scene detection extracts keyframes from the file path. No download step needed.
2. **Transcription:** audio track is extracted with `ffmpeg -vn -acodec pcm_s16le` to a WAV file, then passed to Whisper.

Supported containers: anything ffmpeg can decode (MP4, MOV, MKV, WebM, AVI, etc.).

---

## Discovery Mode Detection

Discovery Mode activates when the source content demonstrates or shows a result rather than teaching a replicable process.

**ContentVerdict.DISCOVERY triggers when either condition is true:**

- Outcome verbs outnumber process verbs **2:1 or greater**
- Fewer than **3 process verbs** found in the entire transcript

**Outcome verb examples:** finished, completed, made, built, got, achieved, ended up with, turned out, resulted in

**Process verb examples:** cut, mix, apply, configure, run, type, click, set, adjust, open, select, install, enter, paste, drag, connect, press

When Discovery Mode triggers, the pipeline does not abort — it continues to generate a skill document but tags each step as `[demonstrated]` or `[inferred]` and assigns per-step confidence. See `references/output-format.md` for the Discovery Mode output schema.

---

## Stage Gate Definitions

The pipeline runs through sequential stages. Each stage must return a non-None result to proceed.

| Stage | Input | Expected Output |
|---|---|---|
| `fetch` | URL or file path | Raw content (text, file handle, or frame list) |
| `extract` | Raw content | Transcript string + metadata dict |
| `analyze` | Transcript + frames | ContentVerdict (INSTRUCTIONAL or DISCOVERY) |
| `parse` | Transcript + verdict | Structured step list |
| `generate` | Step list + metadata | Skill draft (markdown string) |
| `deduplicate` | Skill draft + scan paths | Dedup recommendation |
| `write` | Skill draft + recommendation | Written file path |

**Circuit breaker:** if any stage returns None or raises an exception, the failure is logged to `diagnostic.md`. After **3 cumulative stage failures** in a single run, the pipeline halts and surfaces all failures rather than continuing to a partial output.

Individual stage retries: stages that call external APIs (Whisper, Claude) retry up to 2 times with exponential backoff before counting as a failure.

---

## Red Flags

These conditions are detected during the `analyze` and `parse` stages. Red flags do not halt the pipeline but are recorded in `diagnostic.md` and may lower step confidence scores.

| Flag | Condition | Impact |
|---|---|---|
| Short transcript | Fewer than 50 words extracted | Discovery Mode likely; all steps marked LOW confidence |
| No process verbs | Zero process verbs found in full transcript | ContentVerdict forced to DISCOVERY |
| Step jumps | Transcript jumps from setup/raw-state language to finished/done language with no intermediate steps | Gap steps inserted as `[inferred]` |
| Scanned PDF | `pdftotext` produced zero output; `strings` fallback used | Content quality warning; step count may be low |
| No date found | No publication date could be parsed from source | Freshness marked "unknown age" in skill frontmatter |
| Low frame count | Scene detection returned 0 frames at default threshold | Threshold auto-lowered to 0.15 and retried; noted in diagnostic |
