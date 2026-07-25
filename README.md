# Project 1 — Volatility Regimes with Unsupervised ML

**The question:** can a simple machine-learning model discover market volatility regimes from price alone, with no labels?

Part of a quant × AI learning-in-public series. This is a *learner's* project — the goal is understanding the ML loop, not a production trading system.

🎥 **Watch Episode 1:** _<!-- add YouTube link after upload -->_

## What it does
1. Downloads daily S&P 500 prices (free, via `yfinance`).
2. Builds features describing "how volatile is the market right now" (realized volatility, vol trend).
3. Uses **k-means clustering** to group each day into one of three regimes — calm, medium, stormy.
4. Shows how a naive "sell volatility" proxy would have fared in each regime.
5. Plots the S&P colored by discovered regime → `regimes.png`.

## Run it
```
pip install -r requirements.txt
python regimes.py
```
(Needs internet to download data. Runs on any laptop, no GPU.)

## What you'll learn
- The core ML workflow: data → features → model → evaluate → interpret.
- k-means clustering and why features must be scaled.
- **Lookahead bias** — the trap of using future information to label the past. See the `[LESSON]` comments in `regimes.py`. Fixing it is the next project.

## The video
The episode is built as **code** from the real regime output — a 10-scene animated
walkthrough, rendered locally (no GPU, no paid tools). See [`hyperframes-demo/`](hyperframes-demo/)
for the full video-as-code pipeline.

## Honest caveats
The "short-vol P&L" is a crude teaching proxy, not a real options backtest. Regime labels from clustering are a modeling choice, not ground truth. This is a first step toward exposing regime risk — not a finished tool.
