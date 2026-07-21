# Episode 01 — "The Dangerous Regime Wasn't the One I Expected"
### Quant Corner · building in public
*~5 min · faceless voiceover + slides · built from real output of regimes.py · Educational, not financial advice*

**Pacing:** ~600–700 spoken words ≈ 5 min. Slide cues in brackets. Generate voice in ElevenLabs, pair each block with its slide. Numbers below are YOUR actual results — keep them honest.

---

**[SLIDE 1 — Title]**
I let a machine find market volatility regimes on its own. The most dangerous one it found was not the one I expected.

**[SLIDE 2 — Honest setup]**
Quick honesty up front: I'm a quant by background, learning machine learning in public. This is a real experiment I just ran — the code is open, link below. Let me show you what it found, including the part that surprised me.

**[SLIDE 3 — The question]**
If you sell options, your backtest averages across calm markets and chaotic ones, and that average hides your real risk. So I asked a simple question: can a model find those market regimes by itself — no labels, no telling it what a crash is — just price?

**[SLIDE 4 — What I did]**
I pulled about sixteen years of S&P 500 data — roughly four thousand trading days. I built two features: how volatile the market is right now, and whether that volatility is rising or falling. Then I let an unsupervised model — k-means — sort every day into three groups. I never showed it a single crash.

**[SLIDE 5 — It worked (show colored chart)]**
And it worked. With no labels at all, it dropped its turbulent-day markers right on top of every real crisis — 2011, the 2018 volatility blow-up, the 2020 COVID crash, 2022. It rediscovered market history from price alone.

**[SLIDE 6 — The three regimes]**
But the profiles are where it got interesting. It found three states. Calm: low volatility, stable — about seventy percent of all days. A spike regime: only moderate volatility, but rising fast. And an aftermath regime: the highest volatility of all, but falling.

**[SLIDE 7 — The surprise]**
Here's what I got wrong. I assumed the highest-volatility regime would be the most dangerous for an options seller. It wasn't. The worst losses came from the spike regime — moderate volatility that was climbing fast — not the regime where volatility was highest.

**[SLIDE 8 — The insight]**
Which points at something genuinely useful: for an options seller, it's not how high volatility is that hurts you — it's how fast it's rising. The damage happens on the way into the storm, not once you're already in it. In my data, moderate-and-rising was more dangerous than high-and-falling.

**[SLIDE 9 — The honest caveat]**
Now the honest part, because it matters. I labeled these regimes using the whole history — including the future. That's lookahead bias. It's fine for understanding the past, but you could not trade on it live, because in real time you don't have tomorrow's data. Fixing that — catching the spike as it happens — is the next video.

**[SLIDE 10 — CTA]**
So that's the experiment. The code is open — link below. Run it yourself, and tell me what you find. I'm learning this in public, one project at a time. Next up: killing the lookahead bias and turning this into something you could actually see coming. Subscribe if that's your kind of thing.

**[Footer on every slide]** Educational only. Not financial advice.
