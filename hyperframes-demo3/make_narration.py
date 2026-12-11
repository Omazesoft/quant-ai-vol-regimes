"""Episode 3 narration - edge-tts, same voice as Episodes 1-2 for continuity.
Writes: scenes/<name>.mp3, narration_full.m4a, episode_timeline.js

Every number below comes from ep3_results.json (yfinance ^GSPC, 4261 rows,
2010-01-04 -> 2026-12-10, first signal 2012-01-27, agreement 74.8%).
No number was invented."""
import asyncio, json, os, re, subprocess
from pathlib import Path
import edge_tts, imageio_ffmpeg

HERE = Path(__file__).resolve().parent
SC = HERE / "scenes"; SC.mkdir(exist_ok=True)
FF = imageio_ffmpeg.get_ffmpeg_exe()
VOICE, RATE, GAP = "en-US-AndrewNeural", "-5%", 0.45
# edge-tts passes proxy=None explicitly to ws_connect, which disables aiohttp's
# trust_env proxy detection; pass the VM egress proxy explicitly instead.
# (Value comes from the environment; never printed.)
PROXY = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
# edge-tts builds its SSL context from certifi's bundle, which lacks this
# VM's egress-proxy MITM CA (system bundle: /run/hatch/egress-tls/ca-bundle.pem).
# Point it at the system default context instead.
import ssl as _ssl
import edge_tts.communicate as _comm
_comm.SSL_CTX = _ssl.create_default_context()

BLOCKS = [
 ("hook",     "Episode 2 ended with a warning: still not a real backtest. This episode fixes that — costs, slippage, position sizing, and everything expressed as returns on capital. And the answer is not what I hoped."),
 ("recap",    "Quick recap. The walk-forward signal refits every month on past data only, with a two-year burn-in, and it agrees with the original hindsight labels seventy-four point eight percent of the time. What was missing: transaction costs, slippage, position sizing, and returns on capital. This episode adds all of it."),
 ("method",   "Three steps. First, charge every trade: three basis points base case, with zero and ten shown for comparison, plus two basis points of slippage on days the position actually flips. Second, three ways to size the position: always on, scaled by regime, and targeted at twelve percent volatility. Third, lag every position by one day — a signal you only know at the close cannot be traded at that close."),
 ("chart",    "Here are the equity curves, net of base costs, starting from the first signal in January 2012. Always on ends down thirty-eight percent. Regime-scaled ends up fifty-six percent. Volatility-targeted ends up a hundred percent. Same signal, same data — the sizing is doing the work."),
 ("lag",      "First, the implementation lag alone. For always on, the lag costs nothing — zero point zero percentage points — because the position never changes, so there is nothing to lag. For regime-scaled it costs zero point six two percentage points a year. For volatility-targeted, zero point two eight. The lag is real, but it is not what kills the trade."),
 ("costs",    "Now the costs. Always on barely trades — zero point one flips a year — so costs are almost nothing: zero point three basis points a year, and the result is the same at zero, three, or ten basis points. Regime-scaled trades thirty-one times a year, so costs bite: eighty-seven basis points a year at the base case, and at ten basis points its return falls from three point six percent to one point eight. Volatility-targeted trades five times a year, so costs barely touch it: eleven basis points a year, and it stays above four and a half percent even at ten basis points."),
 ("sizing",   "So the three variants, net of base costs. Always on: minus three point one percent a year, Sharpe minus zero point three seven, max drawdown seventy-six percent. Regime-scaled: plus three point zero percent, Sharpe zero point seven five, drawdown forty-four percent. Volatility-targeted: plus four point eight percent, Sharpe one point three four, drawdown thirty-five percent. The signal does not make selling volatility profitable. Sizing does."),
 ("stress",   "And how fragile is all of this? Change the refit from monthly to quarterly: nothing changes. Change the burn-in: the headline moves by about two percentage points. But change the safe daily move — the buffer — from one point two percent to one point eight percent, and the always-on headline swings from minus twelve point seven percent to plus three point three percent. The whole result hinges on two teaching-proxy parameters: the buffer, and the daily premium."),
 ("verdict",  "Here is the honest answer. After costs and a one-day lag, the always-on proxy loses three point one percent a year — and costs are not the reason, because even at zero costs it loses the same. The regime signal is not a standalone edge for selling volatility. It is a risk switch: it tells you when not to sell it. Size by regime or by volatility, and the same signal turns positive — but remember, that result still rests on the proxy's own assumptions, and the next test is whether any of this works on another asset at all."),
 ("cta",      "The code is open, updated for Episode 3. Run it yourself, change the assumptions, and tell me what survives. I am learning this in public, one honest revision at a time. Subscribe if that is your kind of thing."),
]

def dur(f):
    err = subprocess.run([FF, "-i", str(f)], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", err)
    h, mn, s = m.groups(); return int(h)*3600 + int(mn)*60 + float(s)

async def gen():
    for name, text in BLOCKS:
        await edge_tts.Communicate(text, VOICE, rate=RATE, proxy=PROXY).save(str(SC / f"{name}.mp3"))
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
