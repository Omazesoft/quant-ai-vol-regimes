# Episode 01 — video pipeline (video-as-code)

The animated episode for Project 1, built as **code** from the *real* regime data —
so every number on screen traces back to `../regimes.py`. Runs fully locally on CPU
(no GPU, no paid services): Python + Playwright (headless Chromium) + a pip-bundled
ffmpeg, with free neural TTS.

> Folder name is historical — this started as a HyperFrames experiment; the shipped
> pipeline is plain Python + Playwright.

## Pipeline
```
generate_data.py   →  data.js                 # real regimes from ../sp500_cache.csv
make_narration.py  →  narration_full.m4a       # edge-tts voice + episode_timeline.js
episode.html       →  the 10-scene composition (reads data.js + episode_timeline.js)
render_episode.py  →  episode_final.mp4         # renders frames + muxes the narration
```

Preview the composition anytime by double-clicking **`episode.html`** (it auto-plays).

## Setup (one time)
```bash
pip install playwright imageio imageio-ffmpeg edge-tts pillow
python -m playwright install chromium
# plus the analysis deps: pip install -r ../requirements.txt
```

## Build the episode
```bash
python generate_data.py     # 1. real regime data  -> data.js
python make_narration.py    # 2. narration + timeline
python render_episode.py    # 3. render -> episode_final.mp4  (a few min on a laptop)
```
The renderer restarts Chromium every 200 frames so it won't exhaust memory on
low-RAM machines.

## Notes
- **The charts are real** — this only changes how the true result is *presented*.
  `../regimes.py` remains the source of truth for the analysis.
- Generated media (`*.mp4`, `*.m4a`, `scenes/`) is git-ignored — regenerate from the
  scripts above. The finished video lives on YouTube (linked from the project README).
