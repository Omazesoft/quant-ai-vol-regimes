# HyperFrames demo — animated vol-regimes segment

A prototype of Episode 1's key finding as a **code-rendered video segment**, using
your *real* regime data. Proof that "video as code" beats the matplotlib slideshow
for production value — same honest data, far better motion.

## What's here
- `generate_data.py` — recomputes the real regimes from `../sp500_cache.csv`
  (same k-means + `random_state=42` as `../regimes.py`) → writes `data.js`.
- `data.js` — the real series (4,140 days) + regime stats, generated.
- `segment.html` — the animation. Self-contained; **double-click to preview** it
  playing in your browser right now. Exposes `window.seek(t)` + `window.DURATION`,
  which is exactly the seekable interface HyperFrames renders frame-by-frame.

## Preview it now (no install)
Double-click `segment.html`. It auto-plays an ~18s sequence:
title → the market drawing in, colored by regime, crises popping as they arrive →
the three regime stat chips → the "how fast it's rising" punchline. Click to replay.

## Render it to a real MP4 with HyperFrames

### In Codespaces (recommended — nothing to install)
The devcontainer now ships **Node LTS + ffmpeg + the headless-browser libraries**
HyperFrames needs (see `.devcontainer/devcontainer.json`). So in a Codespace you
just render:
```bash
cd quant-ai/project-01-vol-regimes/hyperframes-demo
npx hyperframes render segment.html --out segment.mp4 --fps 30 --duration 18 --width 1920 --height 1080
```
Then download `segment.mp4` from the file explorer (right-click → Download).
> If you already had the Codespace open before this change, rebuild it first:
> **Ctrl+Shift+P → "Codespaces: Rebuild Container"** so Node gets installed.

### Locally instead
1. **Install Node.js** (LTS) from <https://nodejs.org> (or `winget install OpenJS.NodeJS.LTS`), reopen the terminal.
2. Run the same `npx hyperframes render ...` command above.

Confirm exact flags against the docs — <https://github.com/heygen-com/hyperframes>.
HyperFrames drives `window.seek(t)` across frames, so what you preview is what you
get. Drop `segment.mp4` into your episode edit in place of the static chart.

> Even better once you're set up: because HyperFrames is *built for agents*, you can
> ask Claude Code to tweak the animation ("make the COVID crash zoom in", "add a
> callout when P&L flips negative") and re-render — no timeline editor.

## Regenerate the data
```bash
python generate_data.py    # re-reads the CSV, rewrites data.js
```

## Honest notes
- The **charts stay real** — this only upgrades how the true result is *presented*.
  Keep `regimes.py` as the source of truth for the analysis.
- Runs on CPU (headless browser) — **no GPU needed**, unlike the generative tools.
  It'll render fine on this laptop or in Codespaces.
- New framework: expect some setup friction on the first render.
