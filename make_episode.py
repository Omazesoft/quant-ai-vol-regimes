#!/usr/bin/env python3
"""
make_episode.py  --  one command, one finished video.

Pipeline (fully automated):
  edge-tts voice  ->  data-driven slide frames  ->  animated MP4 with motion.

RUN IT:
    python make_episode.py
    (or:  py make_episode.py)

ONE-TIME SETUP:
    pip install edge-tts matplotlib pandas numpy scikit-learn yfinance
    ffmpeg must be on PATH.  Windows: `winget install Gyan.FFmpeg`  (then reopen terminal)

FOR A NEW EPISODE:
    Edit two things only -> the NARRATION list, and build_frames().  Rerun.  Done.

Output: episode.mp4 in this folder.
"""

import os, sys, asyncio, subprocess

# ------------------------- CONFIG -------------------------
VOICE = "en-US-GuyNeural"     # see all: edge-tts --list-voices  (try en-US-AndrewNeural, en-GB-RyanNeural)
OUT   = "episode.mp4"
W, H  = 1920, 1080
FPS   = 30
ZOOM  = True                  # subtle Ken Burns motion so slides aren't static; set False for plain cuts
TAIL  = 0.4                   # seconds of breathing room after each segment
FADE  = 0.35                  # seconds of fade in/out per clip, for smooth cuts

# ------------------------- NARRATION (edit per episode) -------------------------
NARRATION = [
 "I let a machine find market volatility regimes on its own. The most dangerous one it found was not the one I expected.",
 "Quick honesty up front: I'm a quant by background, learning machine learning in public. This is a real experiment I just ran. The code is open, link below.",
 "If you sell options, your backtest averages across calm markets and chaotic ones, and that average hides your real risk. So I asked: can a model find those regimes by itself, with no labels, just price?",
 "I pulled about sixteen years of S&P 500 data, roughly four thousand trading days. I built two features: how volatile the market is, and whether that volatility is rising or falling. Then I let k-means sort every day into three groups.",
 "And it worked. With no labels, it dropped its turbulent-day markers right on top of every real crisis: 2011, the 2018 volatility blow-up, the 2020 COVID crash, 2022. It rediscovered market history from price alone.",
 "But the profiles are where it got interesting. It found three states. Calm: low volatility, stable. A spike regime: moderate volatility, but rising fast. And an aftermath regime: the highest volatility of all, but falling.",
 "Here's what I got wrong. I assumed the highest-volatility regime would be the most dangerous for an options seller. It wasn't. The worst losses came from the spike regime, moderate volatility that was climbing fast.",
 "Which points at something useful. For an options seller, it's not how high volatility is that hurts you. It's how fast it's rising. The damage happens on the way into the storm, not once you're already in it.",
 "Now the honest part. I labeled these regimes using the whole history, including the future. That's lookahead bias. Fine for understanding the past, but you couldn't trade it live. Fixing that is the next video.",
 "So that's the experiment. The code is open, link below. Run it yourself and tell me what you find. I'm learning this in public, one project at a time. Subscribe if that's your kind of thing.",
]

# ------------------------- DESIGN SYSTEM -------------------------
BG        = "#0B1220"   # near-black navy canvas
INK       = "#F1F5F9"   # primary text
MUTED     = "#8B95A8"   # secondary text / axes / gridlines
ACCENT    = "#38BDF8"   # sky blue - kickers, links, neutral highlight
CALM      = "#34D399"   # emerald - calm regime
SPIKE     = "#FBBF24"   # amber   - spike regime
AFTERMATH = "#F87171"   # coral   - aftermath / crisis regime

# ------------------------- REAL DATA (cached S&P 500 regime analysis) -------------------------
def analyze():
    """Same method as regimes.py: realized-vol features -> k-means -> naive short-vol P&L.
    Cached to sp500_cache.csv so reruns don't need network access."""
    import numpy as np, pandas as pd
    cache = "sp500_cache.csv"
    if os.path.exists(cache):
        close = pd.read_csv(cache, index_col=0, parse_dates=True)["Close"]
    else:
        import yfinance as yf
        df = yf.download("^GSPC", start="2010-01-01", auto_adjust=True, progress=False)
        close = df["Close"].dropna().squeeze()
        close.to_csv(cache, header=["Close"])

    ret = close.pct_change()
    rv_21 = ret.rolling(21).std() * (252 ** 0.5)
    rv_5 = ret.rolling(5).std() * (252 ** 0.5)
    vol_trend = rv_5 - rv_21
    feat = pd.DataFrame({"rv_21": rv_21, "vol_trend": vol_trend}).dropna()

    from sklearn.preprocessing import StandardScaler
    from sklearn.cluster import KMeans
    X = StandardScaler().fit_transform(feat.values)
    km = KMeans(n_clusters=3, n_init=10, random_state=42).fit(X)
    feat = feat.assign(regime=km.labels_)
    order = feat.groupby("regime")["rv_21"].mean().sort_values().index
    remap = {old: i for i, old in enumerate(order)}   # 0=calm, 1=spike, 2=aftermath
    feat["regime"] = feat["regime"].map(remap)

    theta, buffer = 0.0008, 0.015
    pnl_df = ret.to_frame("ret").join(feat["regime"]).dropna()
    pnl_df["pnl"] = theta - (pnl_df["ret"].abs() - buffer).clip(lower=0)
    summary = pnl_df.groupby("regime")["pnl"].agg(mean_daily="mean", days="count")

    stats = feat.groupby("regime")[["rv_21", "vol_trend"]].mean()
    plot_df = close.to_frame("Close").join(feat["regime"]).dropna()
    return dict(close=close, feat=feat, plot_df=plot_df, stats=stats, summary=summary)

# ------------------------- SLIDE FRAMES (edit per episode) -------------------------
def build_frames():
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt, numpy as np
    from matplotlib.patches import FancyBboxPatch, RegularPolygon
    plt.rcParams["font.family"] = "Arial"

    REGIME_COLOR = {0: CALM, 1: SPIKE, 2: AFTERMATH}
    REGIME_NAME  = {0: "CALM", 1: "SPIKE", 2: "AFTERMATH"}

    data = analyze()

    def base_fig():
        return plt.figure(figsize=(W / 100, H / 100), facecolor=BG)

    def overlay(f):
        """Transparent full-canvas text layer. Add LAST so it sits on top of any chart axes."""
        a = f.add_axes([0, 0, 1, 1]); a.set_xlim(0, 10); a.set_ylim(0, 10); a.axis("off")
        return a

    def style_chart(ax):
        ax.set_facecolor(BG)
        for s in ax.spines.values(): s.set_color(MUTED); s.set_alpha(0.3)
        ax.tick_params(colors=MUTED, labelsize=11)
        ax.grid(color=MUTED, alpha=0.15, lw=0.6)
        ax.margins(x=0.01)

    def kicker(a, text, y=9.35):
        a.text(0.55, y, text.upper(), fontsize=15, color=ACCENT, fontweight="bold", ha="left")
        a.plot([0.55, 9.45], [y - 0.32, y - 0.32], color=MUTED, alpha=0.35, lw=1)

    def save(f, n):
        f.savefig(f"frame{n:02d}.png", dpi=100, facecolor=BG)
        plt.close(f)

    # ---- 1. Title ----
    f = base_fig()
    bgax = f.add_axes([0, 0, 1, 1], facecolor=BG)
    bgax.plot(data["close"].index, data["close"].values, color=ACCENT, alpha=0.14, lw=2)
    bgax.axis("off")
    a = overlay(f)
    kicker(a, "Quant AI Lab  ·  Episode 01")
    a.text(5, 6.1, "THE DANGEROUS REGIME", ha="center", fontsize=46, color=INK, fontweight="bold")
    a.text(5, 4.8, "wasn't the one I expected", ha="center", fontsize=28, color=SPIKE, fontweight="bold")
    a.text(5, 1.6, "Unsupervised regime discovery on 16 years of S&P 500 data",
           ha="center", fontsize=15, color=MUTED)
    a.text(5, 1.0, "github.com/quant-ai-research-lab/quant-ai-vol-regimes", ha="center", fontsize=14, color=ACCENT)
    save(f, 1)

    # ---- 2. About ----
    f = base_fig(); a = overlay(f)
    kicker(a, "About this project")
    a.text(5, 6.7, "I'm a quant.", ha="center", fontsize=38, color=INK, fontweight="bold")
    a.text(5, 5.1, "Learning ML in public.", ha="center", fontsize=38, color=ACCENT, fontweight="bold")
    a.text(5, 2.7, "A real experiment, run start to finish.\nThe code is open — link below.",
           ha="center", fontsize=17, color=MUTED, linespacing=1.6)
    save(f, 2)

    # ---- 3. The question ----
    f = base_fig(); a = overlay(f)
    kicker(a, "The question")
    a.text(5, 6.9, "Can a model find", ha="center", fontsize=32, color=INK, fontweight="bold")
    a.text(5, 5.7, "market regimes", ha="center", fontsize=32, color=INK, fontweight="bold")
    a.text(5, 3.9, "by itself?", ha="center", fontsize=46, color=ACCENT, fontweight="bold")
    a.text(5, 1.9, "No labels. Just price.", ha="center", fontsize=17, color=MUTED)
    save(f, 3)

    # ---- 4. Setup: real features over time ----
    feat = data["feat"]
    f = base_fig()
    ax1 = f.add_axes([0.08, 0.50, 0.84, 0.28]); style_chart(ax1)
    ax1.plot(feat.index, feat["rv_21"], color=ACCENT, lw=1.1)
    ax1.set_ylabel("realized vol", color=MUTED, fontsize=11)
    ax2 = f.add_axes([0.08, 0.16, 0.84, 0.26]); style_chart(ax2)
    ax2.plot(feat.index, feat["vol_trend"], color=SPIKE, lw=1.0)
    ax2.axhline(0, color=MUTED, lw=0.8, alpha=0.6)
    ax2.set_ylabel("vol trend", color=MUTED, fontsize=11)
    a = overlay(f)
    kicker(a, "The setup")
    a.text(5, 8.35, "~4,000 trading days  ·  2 features", ha="center", fontsize=24, color=INK, fontweight="bold")
    a.text(5, 0.55, "k-means sorts every day into 3 groups  →", ha="center", fontsize=14, color=MUTED)
    save(f, 4)

    # ---- 5. It worked: real regime-colored price chart with crisis markers ----
    plot_df = data["plot_df"]
    f = base_fig()
    ax = f.add_axes([0.06, 0.14, 0.88, 0.60]); style_chart(ax)
    for r, c in REGIME_COLOR.items():
        m = plot_df["regime"] == r
        ax.scatter(plot_df.index[m], plot_df["Close"][m], s=4, color=c, alpha=0.85, linewidths=0,
                   label=REGIME_NAME[r].title())
    for yr in [2011, 2018, 2020, 2022]:
        win = plot_df[plot_df.index.year == yr]
        if len(win):
            worst = win["Close"].idxmin()
            ax.annotate(str(yr), xy=(worst, plot_df.loc[worst, "Close"]),
                        xytext=(0, -30), textcoords="offset points", ha="center",
                        fontsize=12, color=AFTERMATH, fontweight="bold",
                        arrowprops=dict(arrowstyle="-", color=AFTERMATH, alpha=0.6, lw=1))
    ax.set_ylabel("S&P 500", color=MUTED, fontsize=11)
    leg = ax.legend(loc="upper left", frameon=False, fontsize=12, labelcolor=INK)
    a = overlay(f)
    kicker(a, "Result")
    a.text(5, 8.4, "It worked.", ha="center", fontsize=30, color=CALM, fontweight="bold")
    save(f, 5)

    # ---- 6. Three states: real cluster centers ----
    stats = data["stats"]
    counts = data["feat"]["regime"].value_counts(normalize=True)
    f = base_fig()
    ax = f.add_axes([0.10, 0.12, 0.80, 0.60]); style_chart(ax)
    xpad = (stats["vol_trend"].max() - stats["vol_trend"].min()) * 0.6
    ypad = (stats["rv_21"].max() - stats["rv_21"].min()) * 0.5
    ax.set_xlim(stats["vol_trend"].min() - xpad, stats["vol_trend"].max() + xpad)
    ax.set_ylim(stats["rv_21"].min() - ypad, stats["rv_21"].max() + ypad * 1.6)
    ax.axvline(0, color=MUTED, alpha=0.4, lw=0.8)
    ax.set_xlabel("vol trend  (falling  ←  →  rising)", color=MUTED, fontsize=12)
    ax.set_ylabel("volatility level", color=MUTED, fontsize=12)

    info = {
        0: ("CALM", "low vol, stable", "center", (0, 46)),
        1: ("SPIKE", "moderate vol, rising fast", "right", (-42, 6)),
        2: ("AFTERMATH", "highest vol, falling", "left", (42, 6)),
    }
    for r in [0, 1, 2]:
        x, y = stats.loc[r, "vol_trend"], stats.loc[r, "rv_21"]
        ax.scatter(x, y, s=900, color=REGIME_COLOR[r], alpha=0.85, edgecolors=BG, linewidths=2, zorder=3)
        name, sub, ha, (dx, dy) = info[r]
        pct = f"~{counts[r]*100:.0f}% of days"
        ax.annotate(name, xy=(x, y), xytext=(dx, dy + 30), textcoords="offset points",
                    ha=ha, fontsize=17, color=REGIME_COLOR[r], fontweight="bold")
        ax.annotate(sub, xy=(x, y), xytext=(dx, dy + 10), textcoords="offset points",
                    ha=ha, fontsize=11, color=MUTED)
        ax.annotate(pct, xy=(x, y), xytext=(dx, dy - 8), textcoords="offset points",
                    ha=ha, fontsize=10, color=MUTED)
    a = overlay(f)
    kicker(a, "Result")
    a.text(5, 8.4, "It found 3 states", ha="center", fontsize=28, color=INK, fontweight="bold")
    save(f, 6)

    # ---- 7. The surprise: real P&L by regime ----
    summary = data["summary"]
    f = base_fig()
    ax = f.add_axes([0.14, 0.16, 0.74, 0.48]); style_chart(ax)
    xs = [0, 1, 2]
    vals = [summary.loc[r, "mean_daily"] * 1e4 for r in xs]   # bps/day
    bars = ax.bar(xs, vals, color=[REGIME_COLOR[r] for r in xs], width=0.55, zorder=3)
    ax.axhline(0, color=MUTED, alpha=0.5, lw=0.8)
    ax.set_xticks(xs); ax.set_xticklabels([REGIME_NAME[r] for r in xs], color=INK, fontsize=13, fontweight="bold")
    ax.set_ylabel("mean daily P&L (bps)", color=MUTED, fontsize=12)
    worst = min(xs, key=lambda r: vals[r])
    ax.annotate("worst", xy=(worst, 0), xytext=(0, 12),
                textcoords="offset points", ha="center", fontsize=12, color=SPIKE, fontweight="bold")
    a = overlay(f)
    kicker(a, "The surprise")
    a.text(5, 8.35, "I expected the STORMIEST to hurt most.", ha="center", fontsize=22, color=INK, fontweight="bold")
    a.text(5, 7.55, "It didn't.", ha="center", fontsize=26, color=AFTERMATH, fontweight="bold")
    save(f, 7)

    # ---- 8. The lesson: rising vs falling ----
    spike_idx = feat[feat["regime"] == 1].index
    after_idx = feat[feat["regime"] == 2].index
    f = base_fig()
    if len(spike_idx) > 30:
        seg = feat.loc[spike_idx[len(spike_idx)//2 - 15 : len(spike_idx)//2 + 15], "rv_21"]
        ax1 = f.add_axes([0.10, 0.30, 0.34, 0.30]); style_chart(ax1)
        ax1.plot(range(len(seg)), seg.values, color=SPIKE, lw=2.5)
        ax1.set_xticks([])
    if len(after_idx) > 30:
        seg2 = feat.loc[after_idx[len(after_idx)//2 - 15 : len(after_idx)//2 + 15], "rv_21"]
        ax2 = f.add_axes([0.56, 0.30, 0.34, 0.30]); style_chart(ax2)
        ax2.plot(range(len(seg2)), seg2.values, color=AFTERMATH, lw=2.5)
        ax2.set_xticks([])
    a = overlay(f)
    kicker(a, "The lesson")
    a.text(5, 8.3, "Not how HIGH vol is —", ha="center", fontsize=28, color=INK, fontweight="bold")
    a.text(5, 7.5, "how FAST it's rising.", ha="center", fontsize=32, color=SPIKE, fontweight="bold")
    a.text(2.7, 5.85, "SPIKE — rising", ha="center", fontsize=15, color=SPIKE, fontweight="bold")
    a.text(7.3, 5.85, "AFTERMATH — falling", ha="center", fontsize=15, color=AFTERMATH, fontweight="bold")
    a.text(5, 1.6, "damage happens on the way in, not once you're inside", ha="center", fontsize=14, color=MUTED)
    save(f, 8)

    # ---- 9. Honesty: lookahead bias ----
    f = base_fig(); a = overlay(f)
    a.add_patch(RegularPolygon((5, 7.1), 3, radius=1.0, fill=False, lw=3, color=SPIKE))
    a.text(5, 6.85, "!", ha="center", fontsize=32, color=SPIKE, fontweight="bold")
    kicker(a, "The honest part")
    a.text(5, 4.5, "I used the whole history —", ha="center", fontsize=24, color=INK, fontweight="bold")
    a.text(5, 3.6, "including the future — to label the past.", ha="center", fontsize=24, color=INK, fontweight="bold")
    a.text(5, 2.1, "That's lookahead bias.", ha="center", fontsize=22, color=AFTERMATH, fontweight="bold")
    a.text(5, 1.1, "Fine for hindsight. Not tradable live. Fixing it next.", ha="center", fontsize=14, color=MUTED)
    save(f, 9)

    # ---- 10. Close ----
    f = base_fig()
    bgax = f.add_axes([0, 0, 1, 1], facecolor=BG)
    bgax.plot(data["close"].index, data["close"].values, color=ACCENT, alpha=0.10, lw=2)
    bgax.axis("off")
    a = overlay(f)
    kicker(a, "Quant AI Lab")
    a.text(5, 6.6, "The code is open.", ha="center", fontsize=32, color=INK, fontweight="bold")
    a.text(5, 5.3, "github.com/quant-ai-research-lab/quant-ai-vol-regimes", ha="center", fontsize=16, color=ACCENT, fontweight="bold")
    a.add_patch(plt.Circle((5, 2.9), 0.85, fill=False, lw=3, color=ACCENT))
    a.fill([4.75, 4.75, 5.45], [2.55, 3.25, 2.9], color=ACCENT)  # play-triangle icon
    a.text(5, 1.5, "Subscribe for Episode 02", ha="center", fontsize=17, color=CALM, fontweight="bold")
    save(f, 10)

    print(f"  built {len(NARRATION)} frames")

# ------------------------- ENGINE (no need to edit) -------------------------
def sh(args):
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def dur(f):
    return float(subprocess.check_output(
        ["ffprobe","-v","quiet","-show_entries","format=duration","-of","csv=p=0",f]).strip())

async def synth():
    import edge_tts
    for i, text in enumerate(NARRATION, 1):
        await edge_tts.Communicate(text, VOICE).save(f"seg{i:02d}.mp3")
    print(f"  synthesized {len(NARRATION)} voice clips ({VOICE})")

def make_clip(i):
    d = dur(f"seg{i:02d}.mp3") + TAIL
    img, aud, out = f"frame{i:02d}.png", f"seg{i:02d}.mp3", f"clip{i:02d}.mp4"
    fade = min(FADE, d / 6)
    fade_expr = f"fade=t=in:st=0:d={fade}:color=black,fade=t=out:st={d-fade}:d={fade}:color=black"
    if ZOOM:
        frames = int(d * FPS)
        vf = (f"[0:v]scale={2*W}:{2*H},zoompan=z='min(zoom+0.0007,1.10)':"
              f"d={frames}:s={W}x{H}:fps={FPS},{fade_expr},format=yuv420p[v]")
        try:
            sh(["ffmpeg","-y","-loop","1","-t",f"{d}","-i",img,"-i",aud,
                "-filter_complex",vf,"-map","[v]","-map","1:a",
                "-c:v","libx264","-preset","medium","-pix_fmt","yuv420p",
                "-c:a","aac","-b:a","160k","-t",f"{d}",out]); return out
        except subprocess.CalledProcessError:
            pass  # fall through to no-zoom if this ffmpeg build dislikes zoompan
    sh(["ffmpeg","-y","-loop","1","-t",f"{d}","-i",img,"-i",aud,
        "-vf",f"scale={W}:{H},{fade_expr},format=yuv420p","-r",f"{FPS}",
        "-c:v","libx264","-preset","medium","-c:a","aac","-b:a","160k","-t",f"{d}",out]); return out

def main():
    print("1/3  voice...");  asyncio.run(synth())
    print("2/3  frames..."); build_frames()
    print("3/3  video...")
    clips = [make_clip(i) for i in range(1, len(NARRATION)+1)]
    with open("clips.txt","w") as fh:
        for c in clips: fh.write(f"file {c}\n")
    sh(["ffmpeg","-y","-f","concat","-safe","0","-i","clips.txt","-c","copy",OUT])
    for f in os.listdir("."):
        if f.startswith(("seg","clip","frame")) and f[-4:] in (".mp3",".mp4",".png") and f!=OUT:
            try: os.remove(f)
            except OSError: pass
    os.remove("clips.txt")
    print(f"\nDONE  ->  {os.path.abspath(OUT)}")

if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError as e:
        print("\nMissing a tool. Install once:  pip install edge-tts matplotlib pandas numpy scikit-learn yfinance")
        print("and make sure ffmpeg is on PATH (Windows: winget install Gyan.FFmpeg, then reopen terminal).")
        print("Detail:", e)
        sys.exit(1)
