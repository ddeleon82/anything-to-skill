# Frame Sampling

How `anything-to-skill` extracts, processes, and aligns video frames for multimodal analysis.

---

## Interval Extraction (Proven Default)

Frames are extracted at fixed time intervals using ffmpeg's `fps` filter:

```bash
ffmpeg -i /tmp/video.mp4 -vf "fps=1/15,scale=1920:-1" -q:v 2 /tmp/frames/frame-%03d.jpg
```

**`fps=1/15`** — one frame every 15 seconds. This captures tool UIs, settings panels, prompt text, generated outputs, and workflow transitions without over-sampling static talking-head footage.

**Performance:** 88 frames from a 22min video in 28 seconds. 55 frames from a ~14min video. Consistently reliable.

This replaced the original scene-detection approach (`select='gt(scene,THRESHOLD)'`) which was speculative and untested. Interval sampling is simpler, faster, and produces more predictable coverage.

---

## Video Download Spec

Before frame extraction, the video must be downloaded:

```bash
yt-dlp -f "bestvideo[height<=720]+bestaudio/best[height<=720]" \
  --merge-output-format mp4 -o "/tmp/video.mp4" "URL"
```

- **720p max** — limits file size to 36-100MB. Higher resolutions waste bandwidth without improving frame analysis quality at 1920px output width.
- **MP4 merge format** — ensures ffmpeg compatibility.
- **`/tmp/` output** — never download to the project directory.

---

## Cleanup

**The video file MUST be deleted immediately after frame extraction:**

```bash
rm /tmp/video.mp4
```

This is not optional. Video files are 36-100MB and serve no purpose after frames are extracted.

Frame directories (`/tmp/frames/` or `/tmp/yt-frames-*`) are kept during analysis and deleted after the skill is written.

---

## Resolution

All frames are output at **1920px wide** with aspect ratio preserved (`scale=1920:-1`). This provides enough detail to read:

- Tool UI text and labels
- Settings panel values
- Prompt text in input fields
- URLs in browser address bars
- Button labels and menu items

Output format: JPEG at quality level 2 (`-q:v 2`), which balances file size with readability.

---

## Frame Count Expectations

| Video Length | Expected Frames (at 1/15s) |
|---|---|
| 5 minutes | ~20 |
| 10 minutes | ~40 |
| 15 minutes | ~60 |
| 20 minutes | ~80 |
| 30 minutes | ~120 |

There is no hard frame cap. All frames are analyzed. For very long videos (30+ min), consider using parallel subagents to analyze frame batches concurrently.

---

## Timestamp Alignment

Each frame has an implicit timestamp based on its position: `frame_number * 15` seconds.

Frames are aligned to the nearest VTT transcript segment by comparing the frame's timestamp to each segment's start time:

```python
def align_frame_to_segment(frame_ts, segments):
    return min(segments, key=lambda s: abs(s["start"] - frame_ts))
```

The result is `(frame_path, segment)` pairs. During analysis, each frame is presented alongside its aligned transcript text — what was said and what was shown at the same moment.

If a frame falls between two segments and the gap is greater than 5 seconds, it's flagged as "between segments" — the model can still use it but alignment confidence is lower.

---

## Token Cost

Each frame costs approximately **1000 tokens** when passed to the model.

| Frame Count | Token Cost |
|---|---|
| 20 frames (5min video) | ~20,000 tokens |
| 60 frames (15min video) | ~60,000 tokens |
| 88 frames (22min video) | ~88,000 tokens |

For videos producing 60+ frames, use subagents for frame analysis to avoid overloading the main context window. Split frames into batches (e.g., frames 1-30 and 31-60) and analyze in parallel.

---

## What Frames Catch That Transcript Misses

This is the core justification for frame analysis. Proven in testing:

1. **Tool UI details** — model dropdowns, feature buttons, panel contents
2. **Exact settings** — model name, quality preset, resolution, aspect ratio
3. **URLs** — visible in browser address bar, never spoken
4. **Prompt text** — exact wording in input fields vs paraphrased in speech
5. **Correct names** — actual tool/brand names vs auto-caption phonetic mangling
6. **Feature discovery** — UI features shown but not verbally explained
7. **Output quality** — what the generated result actually looks like

**Conclusion:** Transcript-only analysis misses ~30-40% of actionable detail. Frame analysis is not optional for high-quality skills.
