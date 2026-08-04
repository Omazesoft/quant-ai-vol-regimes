"""Episode 2 narration - edge-tts, same voice as Episode 1 for continuity.
Writes: scenes/<name>.mp3, narration_full.m4a, episode_timeline.js"""
import asyncio, json, re, subprocess
from pathlib import Path
import edge_tts, imageio_ffmpeg

HERE = Path(__file__).resolve().parent
SC = HERE / "scenes"; SC.mkdir(exist_ok=True)
FF = imageio_ffmpeg.get_ffmpeg_exe()
VOICE, RATE, GAP = "en-US-AndrewNeural", "-5%", 0.45

BLOCKS = [
 ("hook",     "I fixed the lookahead bias from last episode. The finding I was proud of did not survive intact."),
 ("recap",    "Quick recap. Last time, an unsupervised model found three volatility regimes in the S and P 500, fit on the whole history. I flagged the honest problem on camera: that is lookahead bias. You could not have traded on it live. This episode fixes that, for real."),
 ("method",   "This time, the model only ever sees the past. It refits every month, using only data available up to that point, a genuine walk-forward signal, with a two-year burn-in before it can say anything at all."),
 ("chart",    "Watch what a live version of this signal actually would have seen, day by day, with no peek at the future."),
 ("agreement","Here is the first surprise. Compared to the original hindsight labels, the walk-forward signal agrees only seventy-three point eight percent of the time. More than one in four days, removing the peek at the future changes the answer."),
 ("pnl",      "Last episode's cleanest finding was that the rising-volatility regime was worse than the falling one, by about two to one. Under a fair, real-time test, that gap almost vanishes. Rising: negative thirteen point three basis points a day. Falling, highest vol: negative thirteen point five. Statistically, a tie."),
 ("burnin",   "And fixing lookahead bias reveals a cost you cannot see until you build it. The signal needs two years of history before it exists at all. It completely missed the 2011 debt crisis. Not bad luck. Structurally invisible, because a live version of this system did not exist yet in August of 2011."),
 ("insight",  "The real lesson here is not about volatility regimes. It is that backtests lie a little, and the only way to find out how much is to build the walk-forward version and watch the story change in front of you."),
 ("caveat",   "Now the next honest gap, because it matters. This still is not a real backtest. No transaction costs, no slippage, and a monthly refit is a modeling choice, not a law of nature. Stress-testing those choices is next."),
 ("cta",      "The code is open, updated for the walk-forward version. Run it yourself, and tell me what changes. I am learning this in public, one honest revision at a time. Subscribe if that is your kind of thing."),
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
