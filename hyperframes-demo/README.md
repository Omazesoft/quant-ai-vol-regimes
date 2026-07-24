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

## Render it to a real MP4

### Included renderer (works today) — `render.mjs`
`segment.html` exposes a deterministic `window.seek(t)`. `render.mjs` drives it
frame-by-frame in a headless browser and encodes the frames with ffmpeg — so the MP4
matches the preview exactly, with no dependency on any framework's format.

In the Codespace (or any machine with Node):
```bash
cd hyperframes-demo
sudo apt-get update && sudo apt-get install -y ffmpeg   # if not already present
npm i playwright
npx playwright install --with-deps chromium             # browser + system libs
node render.mjs                                          # -> segment.mp4
```
Then right-click `segment.mp4` → **Download**. (~540 frames at 1920x1080 — a couple
of minutes on a small Codespace.)

### Native HyperFrames (future)
HyperFrames renders compositions written to *its* format — a `#root` element with
`data-*` clip timing and GSAP timelines registered on `window.__timelines`, seeked via
Chrome's `beginFrame`. Our prototype is a self-contained canvas + a plain `seek(t)`, so
`hyperframes render` would need porting to that model (and their timing API is
currently under-documented). Worth doing if we standardize on HyperFrames — but
`render.mjs` gets the same MP4 today without it.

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
