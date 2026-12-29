# Segweave

[简体中文](README.zh-CN.md)

**Weave short AI-generated video segments into one clear, deliverable video.**

AI video generators usually produce 4–15 seconds at a time. Making a 30-, 60-, or
90-second piece therefore becomes a chain of small jobs: extract the last frame,
use it as the next segment's start frame, join the segments, inspect every seam,
then encode a file that still looks sharp on a phone.

Segweave is a small, local, model-agnostic CLI for that post-generation workflow.
Use Veo, Kling, Runway, Seedance, Luma, a local model, or plain camera clips —
Segweave only works with the files you already have. It does not call a model API,
upload your footage, bundle model weights, or require a GPU.

## Why not just run FFmpeg yourself?

You can, and Segweave is transparently built on FFmpeg. The value is removing the
parts creators repeatedly get wrong:

- Generated segments often differ in resolution, frame rate, sample rate, or
  whether they contain audio at all. Segweave normalizes them before joining.
- A hard cut is usually correct for last-frame continuation, while a short
  crossfade is better when two shots do not quite line up. Segweave makes that
  choice explicit instead of hiding it in a filter graph.
- Silent segments receive matching silent audio, so a chain does not fail halfway
  because one model returned no audio track.
- Delivery encoding keeps the source resolution by default, uses H.264/yuv420p,
  AAC, and `faststart`, instead of over-compressing the result into a blurry file.
- Seam contact sheets let you inspect joins before publishing.

## Requirements

- Python 3.10+
- `ffmpeg` and `ffprobe` on your `PATH`, with `libx264` support

Install FFmpeg with your system package manager, for example:

```bash
# macOS
brew install ffmpeg

# Ubuntu / Debian
sudo apt install ffmpeg
```

## Install

Until the first PyPI release, install from a local checkout:

```bash
git clone https://github.com/FOXing-007/segweave.git
cd segweave
python -m pip install .
segweave --help
```

For development:

```bash
python -m pip install -e ".[dev]"
pytest
ruff check .
```

## The last-frame continuation workflow

Generate segment 1 with your preferred model, then extract its hand-off frame:

```bash
segweave probe seg1.mp4
segweave last-frame seg1.mp4 seg1-last.png
```

Use `seg1-last.png` as the start image for segment 2. Repeat for each segment.
When all segments are ready, join them with a hard cut — the frames already
match, so a crossfade would only create ghosting:

```bash
segweave concat joined.mp4 seg1.mp4 seg2.mp4 seg3.mp4
```

Inspect the seams at the expected join times:

```bash
segweave seams joined.mp4 seam-sheet.png --at 8,16
segweave scenes joined.mp4
```

Finally, encode the delivery file without downscaling it:

```bash
segweave deliver joined.mp4 final.mp4 --crf 20
```

## Commands

| Command | Purpose |
|---|---|
| `segweave probe VIDEO` | Show resolution, fps, duration, codecs, and audio presence as JSON. |
| `segweave last-frame VIDEO OUT.png` | Extract the final frame for next-segment continuation. |
| `segweave first-frame VIDEO OUT.png` | Extract the opening frame. |
| `segweave concat OUT.mp4 SEG1 SEG2 [...]` | Normalize and hard-cut join segments. Best for last-frame chains. |
| `segweave stitch OUT.mp4 SEG1 SEG2 [...] --fade 0.35` | Join with a short video/audio crossfade at each seam. |
| `segweave seams VIDEO OUT.png --at 8,16` | Build a contact sheet around known seam timestamps. |
| `segweave scenes VIDEO` | List likely scene-change timestamps. |
| `segweave deliver IN.mp4 OUT.mp4 --crf 20` | Encode a clear, phone-friendly H.264/AAC MP4. |

Outputs are never overwritten unless you pass `--force`.

## Choosing concat or stitch

Use **`concat`** when the next segment was generated from the previous segment's
last frame, or when you intentionally want a clean editorial cut.

Use **`stitch`** when independently generated shots almost match but a hard cut
jumps. Keep the fade short — around 0.25–0.4 seconds. Longer fades make moving
subjects look transparent and ghosted.

## Optional external tools

Segweave deliberately does not bundle large binaries or models. If a single
hand-off frame needs repair or upscaling, you can process that still image with
an external tool such as Real-ESRGAN before generating the next segment. Frame
interpolation tools such as RIFE can also be used externally for a very short
problem section. Those tools are optional, have their own licenses, and are not
required for Segweave's core workflow.

## Project status

Segweave is at an early `0.1.0` stage. The core commands are tested with synthetic
FFmpeg clips, including mismatched sizes, frame rates, and missing audio. Real
creator footage is the best test data: if a seam, timestamp, or audio case breaks,
please open an issue with the `segweave probe` output for each segment (never
share private footage or credentials).

See [ROADMAP.md](ROADMAP.md) for planned work and [CONTRIBUTING.md](CONTRIBUTING.md)
to help.

## License

MIT. See [LICENSE](LICENSE).
