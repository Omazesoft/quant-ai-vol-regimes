"""Generate the episode narration scene-by-scene with edge-tts and build the timeline.

Writes:  scenes/<name>.mp3, narration_full.m4a, episode_timeline.js
Run:     python make_narration.py

The timeline (per-scene start/duration) is what episode.html reads to sync the
visuals to the voice. Regenerate this whenever you change the script or voice.
"""
import asyncio, json, re, subprocess
from pathlib import Path
import edge_tts, imageio_ffmpeg

HERE = Path(__file__).resolve().parent
SC = HERE / "scenes"; SC.mkdir(exist_ok=True)
FF = imageio_ffmpeg.get_ffmpeg_exe()
VOICE, RATE, GAP = "en-US-AndrewNeural", "-5%", 0.45  # deliberate pace + breathing room

BLOCKS = [
 ("title",   "I let a machine find market volatility regimes on its own. The most dangerous one it found was not the one I expected."),
 ("setup",   "Quick honesty up front: I'm a quant by background, learning machine learning in public. This is a real experiment I just ran. The code is open, link below."),
 ("question","If you sell options, your backtest averages across calm markets and chaotic ones, and that average hides your real risk. So I asked a simple question: can a model find those market regimes by itself? No labels, no telling it what a crash is. Just price."),
 ("method",  "I pulled about sixteen years of S and P 500 data, roughly four thousand trading days. I built two features: how volatile the market is right now, and whether that volatility is rising or falling. Then I let an unsupervised model, k-means, sort every day into three groups. I never showed it a single crash."),
 ("worked",  "And it worked. With no labels at all, it dropped its turbulent-day markers right on top of every real crisis: twenty-eleven, the twenty-eighteen volatility blow-up, the twenty-twenty COVID crash, twenty-twenty-two. It rediscovered market history from price alone."),
 ("regimes", "But the profiles are where it got interesting. It found three states. Calm: low volatility, stable, about seventy percent of all days. A spike regime: only moderate volatility, but rising fast. And an aftermath regime: the highest volatility of all, but falling."),
 ("surprise","Here's what I got wrong. I assumed the highest-volatility regime would be the most dangerous for an options seller. It wasn't. The worst losses came from the spike regime, moderate volatility that was climbing fast, not the regime where volatility was highest."),
 ("insight", "Which points at something genuinely useful. For an options seller, it's not how high volatility is that hurts you. It's how fast it's rising. The damage happens on the way into the storm, not once you're already in it. In my data, moderate-and-rising was more dangerous than high-and-falling."),
 ("caveat",  "Now the honest part, because it matters. I labeled these regimes using the whole history, including the future. That's lookahead bias. It's fine for understanding the past, but you couldn't trade on it live, because in real time you don't have tomorrow's data. Fixing that, catching the spike as it happens, is the next video."),
 ("cta",     "So that's the experiment. The code is open, link below. Run it yourself, and tell me what you find. I'm learning this in public, one project at a time. Next up: killing the lookahead bias and turning this into something you could actually see coming. Subscribe if that's your kind of thing."),
]

def dur(f):
    err = subprocess.run([FF, "-i", str(f)], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", err)
    h, mn, s = m.groups(); return int(h)*3600 + int(mn)*60 + float(s)

async def gen():
    for name, text in BLOCKS:
        await edge_tts.Communicate(text, VOICE, rate=RATE).save(str(SC / f"{name}.mp3"))
asyncio.run(gen())

subprocess.run([FF, "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", str(GAP),
                "-c:a", "libmp3lame", str(SC / "sil.mp3")], capture_output=True)

timeline, t, lines = [], 0.0, []
for i, (name, _) in enumerate(BLOCKS):
    d = dur(SC / f"{name}.mp3")
    timeline.append({"name": name, "start": round(t, 3), "dur": round(d, 3)})
    t += d
    lines.append(f"file '{name}.mp3'")
    if i < len(BLOCKS) - 1:
        lines.append("file 'sil.mp3'"); t += GAP
(SC / "list.txt").write_text("\n".join(lines))
TOTAL = round(t, 3)

subprocess.run([FF, "-y", "-f", "concat", "-safe", "0", "-i", str(SC / "list.txt"),
                "-c:a", "aac", "-b:a", "192k", str(HERE / "narration_full.m4a")],
               capture_output=True, cwd=str(SC))

(HERE / "episode_timeline.js").write_text(
    "const TIMELINE = " + json.dumps(timeline) + ";\nconst TOTAL = " + str(TOTAL) + ";\n")
print(f"narration built: {TOTAL}s ({TOTAL/60:.2f} min)")
for s in timeline:
    print(f"  {s['start']:6.1f}  +{s['dur']:5.1f}  {s['name']}")
