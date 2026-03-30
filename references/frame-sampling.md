# Frame Sampling

How `anything-to-skill` selects, processes, and aligns video frames for multimodal analysis.

---

## Scene Detection

Frames are selected using ffmpeg's `select` filter with a scene change score threshold:

```
ffmpeg -i input.mp4 -vf "select='gt(scene,THRESHOLD)',scale=1024:-1" -vsync vfr frames/%04d.jpg
```

The `gt(scene,THRESHOLD)` expression scores each frame against the previous frame using pixel difference. A score above the threshold indicates a meaningful scene change — a new step, a tool switch, a visible state change — and that frame is selected.

**Default threshold: 0.3**

This catches major transitions (new shot, different background, significant visual change) without over-sampling static talking-head footage or slow pans.

---

## Threshold Auto-Lowering

If scene detection at 0.3 returns zero frames, the pipeline automatically retries at **0.15** before falling back to uniform interval sampling.

The retry is logged in `diagnostic.md`:

```
[WARN] Scene detection at threshold=0.3 returned 0 frames. Retrying at threshold=0.15.
[INFO] Retry returned N frames.
```

If 0.15 also returns zero frames, the pipeline falls back to extracting one frame every 30 seconds up to the 40-frame cap.

---

## Frame Cap

Maximum **40 frames per video**, regardless of video length or how many scene changes are detected.

When scene detection produces more than 40 candidates, frames are selected by distributing evenly across the video timeline — not by taking the first 40. This ensures coverage of the full video rather than front-loading on an intro-heavy segment.

---

## Resize

All frames are resized to **1024px wide** with aspect ratio preserved (`scale=1024:-1` in the ffmpeg filter). This keeps images at a consistent, model-friendly resolution without unnecessary token overhead from high-res captures.

Output format: JPEG at default ffmpeg quality (approximately 75%). PNG is not used; the file size savings of JPEG are worth the minor quality trade-off for instructional content.

---

## Timestamp Alignment

Each extracted frame is assigned a timestamp from ffmpeg's `pts_time` (presentation timestamp in seconds). This timestamp is matched to the nearest transcript segment by comparing the frame's `pts_time` to each segment's `start` time.

Matching logic:

```python
def align_frame_to_segment(frame_ts, segments):
    return min(segments, key=lambda s: abs(s["start"] - frame_ts))
```

The result is a list of `(frame_path, segment)` pairs used during parsing. When the LLM is asked to identify steps, each frame is presented alongside its aligned transcript segment, giving the model both what was said and what was shown at approximately the same moment.

If a frame falls between two segments and the gap is greater than 5 seconds, the frame is flagged as "between segments" in the payload — the model can still use it, but alignment confidence is lower.

---

## Token Efficiency

Each frame passed to the model costs approximately **1000 tokens** (varies slightly by image content and resolution).

At 40 frames and an average 1000 tokens per frame, frame sampling contributes up to **~40,000 tokens** to the context window before any transcript or prompt text. This is the primary reason for the 40-frame cap.

Guidelines for managing token cost:

- For videos under 3 minutes, scene detection usually returns fewer than 15 frames at threshold 0.3 — well within budget.
- For videos over 20 minutes, the 40-frame cap is almost always the binding constraint. The even-distribution selection ensures the cap doesn't hide the back half of a long tutorial.
- If you need to reduce token usage further, raise the threshold to 0.4 or 0.5 in the config to select only the sharpest transitions.
- Frame sampling is skipped entirely for audio-only sources (podcasts, music) and pure-text sources (websites, PDFs).
