# Quant AI Lab — Episode 3 plan

## Premise
"Can you actually trade the regimes?" — Episode 2's caveat, answered with
numbers: costs, slippage, position sizing, returns on capital, stress tests.
Same HyperFrames pipeline as Episodes 1–2 (1920×1080, edge-tts
en-US-AndrewNeural at −5%, ~2:30).

## Status (2026-12-10, updated after the run)
- DONE: venv a local venv created; analysis run; narration built;
  episode rendered and verified. Video: `hyperframes-demo3/episode_final.mp4`
  (1920×1080, 4:10, h264 + AAC narration).
- DATA USED: yfinance live ^GSPC, 4,261 rows, 2010-01-04 → 2026-12-10
  (cache NOT used — yfinance worked). Agreement 74.8% (not 73.8% — fresh
  data through Dec 2026, first signal 2012-01-27). Per-regime gross:
  calm +5.6, spike −13.7, stormy −14.1 bps/day.
- HEADLINE (net @3bps + 2bps slip, lagged, from first signal):
  always-on −3.13% CAGR / Sharpe −0.37 / MDD −76.4%;
  regime-scaled +3.04% / 0.75 / −43.7%; vol-targeted +4.79% / 1.34 / −34.6%.
  Costs do NOT kill always-on — it loses 3.12% even at 0 bps. Sizing is what
  turns the signal positive. Stress range −12.7% to +3.3% (spread 15.9pp);
  most fragile assumption is the buffer (1.2% → −12.66%, 1.8% → +3.28%).
- RUNTIME NOTES for a re-run: edge-tts needs the VM egress proxy passed
  explicitly plus the system SSL context (see make_narration.py comments);
  aiohttp in this venv is patched to accept `Connection: upgrade, close`
  (server sends that; stock aiohttp demands exactly `upgrade`). Full render
  was split into 13×600-frame segments via render_segment.py (a single
  render is SIGTERM-killed at ~5.5 min); segments concatenated + narration
  muxed with ffmpeg. Captions ready: `../ep03-captions-en.srt` (60 cues).
- NOT DONE: no upload to YouTube, no GitHub push (per instructions).

## Execution checklist (once authorized)
1. Create venv (e.g. a local venv), `pip install` numpy pandas
   scikit-learn yfinance edge-tts playwright imageio imageio-ffmpeg,
   `playwright install chromium` (or point Playwright at
   a local Chrome via `CHROME_PATH`).
2. `python regimes_ep3_costs.py` from the repo root —
   verify it prints a real data source + row count + date range, then read the
   printed numbers. Confirm agreement ≈ 73.8% if the cache was used.
3. Write the honest one-paragraph conclusion from the actual numbers.
   If costs/sizing kill the edge, that IS the story — say so plainly.
4. Fill the narration BLOCKS below with the REAL numbers from
   `ep3_results.json`. Do not invent any number.
5. `cd hyperframes-demo3 && python generate_data.py` → `data.js`.
6. Write `make_narration.py` (copy the demo2 pattern, new BLOCKS),
   run it → `episode_timeline.js` + `narration_full.m4a`.
7. Write `episode.html` (copy demo2 styling; scenes below; equity-curve
   canvas chart from `EP3_DATA.variants[*].equity`; HTML bars for the
   sensitivity grid).
8. Copy `render_episode.py` from demo2 (it reads `episode_timeline.js` and
   `narration_full.m4a`; no changes needed except it must run under the venv
   with Playwright + the working Chrome).
9. Render, frame-check cover + equity-chart scene + sensitivity scene,
   verify 1920×1080 with narration. Do NOT upload to YouTube, do NOT push
   to GitHub.

## Scene plan (10 scenes, mirroring Ep 2)
1. **hook** — "Episode 2 ended with a warning: still not a real backtest.
   This episode fixes that. And the answer is not what I hoped."
2. **recap** — Walk-forward signal, 2-year burn-in, 73.8% agreement.
   What was missing: costs, slippage, sizing, returns on capital.
3. **method** — 3 steps: charge every trade (3 bps base, 0/10 shown);
   slippage 2 bps on flip days; three sizing variants (always-on,
   regime-scaled, vol-targeted). Positions lagged one day — a signal known
   only at the close cannot be traded at that close.
4. **chart** — Equity curves, net of base costs, all three variants.
   [FILL: which variant ends highest, and by how much.]
5. **lag** — The implementation lag alone: always-on gross unlagged vs
   lagged 1 day. [FILL: CAGR both, pp lost to the lag.]
6. **costs** — Sensitivity grid: net CAGR at 0 / 3 / 10 bps per variant.
   [FILL: cost drag bps/year at base; does 10 bps flip any variant negative?]
7. **sizing** — Regime-scaled and vol-targeted vs always-on.
   [FILL: net CAGR + Sharpe + max drawdown for each; flips/year for each.]
8. **stress** — Refit monthly vs quarterly; burn-in 1y / 2y / 3y;
   theta and buffer sensitivity. [FILL: headline CAGR range across configs.]
9. **verdict** — The honest conclusion paragraph (see below).
   The regime signal tells you when NOT to sell vol — [FILL: does it tell
   you when TO sell it? Answer from the numbers, not from hope.]
10. **cta** — Code is open, updated for Episode 3. Run it, change the
    assumptions, tell me what survives. Next up: [Ep 4 candidate — does the
    signal work on another asset, or how many regimes are there really?]

## Narration placeholders — fill ONLY from ep3_results.json
- agreement_pct, first_signal_date
- per_regime gross bps/day (calm / spike / stormy)
- always-on: gross unlagged CAGR + Sharpe; gross lagged CAGR + Sharpe
- per variant (always / regime / voltarget): net @3bps CAGR, Sharpe,
  max drawdown, cost drag bps/yr, flips/yr, turnover/yr
- sensitivity: net CAGR at 0 / 3 / 10 bps per variant
- stress: headline CAGR range (min–max), and the single most fragile
  assumption (the config that moves the result most)

## Proposed title + description (finalize numbers after the run)
Title: "Can You Actually Trade the Regimes? Costs, Slippage and Sizing
| Quant AI Lab Ep. 3"

Description skeleton (chapters from the scene starts in episode_timeline.js):
Episode 2 left a warning on screen: still not a real backtest. This episode
fixes that — transaction costs, slippage, position sizing, and everything
expressed as returns on capital. The answer is [honest one-liner from the
numbers].

What changed: [3 bullets from the real results]
Code is open: https://github.com/Omazesoft/quant-ai-vol-regimes
Chapters: [from timeline]
Watch Episode 2: https://youtu.be/1HsZeN55yFY
Educational only — not financial advice.
#QuantFinance #MachineLearning #Backtesting #WalkForward #AI #python

## Honest conclusion (one paragraph — WRITE AFTER THE RUN)
[To be written from ep3_results.json. Template: "After costs and a one-day
implementation lag, the always-on short-vol proxy earns [X]% CAGR at [Y]
Sharpe with a [Z]% max drawdown. Sizing by regime [helps / does not save it]:
[FILL]. The result is [robust / fragile] — changing [assumption] moves the
headline by [N]pp. So the regime signal is best used as [FILL: a risk switch
that tells you when not to sell volatility, not a standalone edge / ...].
That is the honest answer, and it is why the next episode tests [FILL]."]
