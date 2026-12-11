#!/usr/bin/env python3
"""Build SRT caption files for Quant AI Lab Ep 1 and Ep 2 from the repo's
narration scripts + timelines. One cue per ~10 words, time split by word count.
Numbers/dates normalized to digits (standard caption style)."""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent

NORM = [
    ("S and P 500", "S&P 500"),
    ("twenty-eleven", "2011"),
    ("twenty-eighteen", "2018"),
    ("twenty-twenty-two", "2022"),
    ("twenty-twenty", "2020"),
    ("seventy-three point eight percent", "73.8%"),
    ("seventy percent", "70%"),
    ("negative thirteen point three basis points", "-13.3 basis points"),
    ("negative thirteen point five", "-13.5"),
    ("two to one", "2-to-1"),
]

def normalize(t):
    for a, b in NORM:
        t = t.replace(a, b)
    return t

def parse_timeline(js_path):
    txt = Path(js_path).read_text()
    return [(m.group(1), float(m.group(2)), float(m.group(3)))
            for m in re.finditer(r'\{"name": "(\w+)", "start": ([\d.]+), "dur": ([\d.]+)\}', txt)]

def split_words(text, start, dur, max_words=10):
    words = text.split()
    cues, i = [], 0
    total = len(words)
    while i < total:
        chunk = words[i:i + max_words]
        # avoid a lone-word tail: pull one word back
        if 0 < total - (i + len(chunk)) < 4:
            chunk = words[i:]
        frac0 = i / total
        frac1 = (i + len(chunk)) / total
        cues.append((start + dur * frac0, start + dur * frac1, " ".join(chunk)))
        i += len(chunk)
    return cues

def fmt(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def write_srt(blocks, timeline, out):
    cues = []
    for (name, start, dur), text in zip(timeline, blocks):
        cues += split_words(normalize(text), start, dur)
    with open(out, "w") as f:
        for i, (s, e, t) in enumerate(cues, 1):
            # wrap to max 2 lines, ~42 chars each
            words, lines, cur = t.split(), [], ""
            for w in words:
                if len(cur) + 1 + len(w) > 42 and cur:
                    lines.append(cur); cur = w
                else:
                    cur = (cur + " " + w).strip()
            lines.append(cur)
            f.write(f"{i}\n{fmt(s)} --> {fmt(e)}\n" + "\n".join(lines[:2]) + "\n\n")
    print(f"{out}: {len(cues)} cues")

# --- Episode 1: paragraphs of ep01-narration.txt in block order ---
ep1_text = (ROOT / "ep01-narration.txt").read_text()
ep1_blocks = [p.replace("\n", " ").strip() for p in ep1_text.strip().split("\n\n")]
ep1_tl = parse_timeline(ROOT / "hyperframes-demo/episode_timeline.js")
assert len(ep1_blocks) == len(ep1_tl) == 10, (len(ep1_blocks), len(ep1_tl))
write_srt(ep1_blocks, ep1_tl, ROOT / "ep01-captions-en.srt")

# --- Episode 2: BLOCKS from make_narration.py ---
m = re.search(r"BLOCKS = \[(.*?)\n\]", (ROOT / "hyperframes-demo2/make_narration.py").read_text(), re.S)
ep2_blocks = re.findall(r'\("(\w+)",\s*"((?:[^"\\]|\\.)*)"[,)]', m.group(1))
ep2_tl = parse_timeline(ROOT / "hyperframes-demo2/episode_timeline.js")
assert len(ep2_blocks) == len(ep2_tl) == 10, (len(ep2_blocks), len(ep2_tl))
write_srt([t for _, t in ep2_blocks], ep2_tl, ROOT / "ep02-captions-en.srt")
print("done")
