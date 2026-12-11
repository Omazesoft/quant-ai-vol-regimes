#!/usr/bin/env python3
"""Build ep03-captions-en.srt from make_narration.py BLOCKS + episode_timeline.js.
Same pattern as build_captions.py: ~10 words per cue, time split by word count,
spoken number words normalized to digits (standard caption style)."""
import json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent

NORM = [
    ("seventy-four point eight percent", "74.8%"),
    ("three basis points", "3 basis points"),
    ("zero and ten", "0 and 10"),
    ("two basis points", "2 basis points"),
    ("twelve percent", "12%"),
    ("thirty-eight percent", "38%"),
    ("fifty-six percent", "56%"),
    ("a hundred percent", "100%"),
    ("zero point zero percentage points", "0.0 percentage points"),
    ("zero point six two percentage points", "0.62 percentage points"),
    ("zero point two eight", "0.28"),
    ("zero point one flips a year", "0.1 flips a year"),
    ("zero point three basis points a year", "0.3 basis points a year"),
    ("thirty-one times a year", "31 times a year"),
    ("eighty-seven basis points a year", "87 basis points a year"),
    ("three point six percent", "3.6%"),
    ("one point eight", "1.8%"),
    ("five times a year", "5 times a year"),
    ("eleven basis points a year", "11 basis points a year"),
    ("four and a half percent", "4.5%"),
    ("ten basis points", "10 basis points"),
    ("minus three point one percent a year", "-3.1% a year"),
    ("minus zero point three seven", "-0.37"),
    ("seventy-six percent", "76%"),
    ("plus three point zero percent", "+3.0%"),
    ("zero point seven five", "0.75"),
    ("forty-four percent", "44%"),
    ("plus four point eight percent", "+4.8%"),
    ("one point three four", "1.34"),
    ("thirty-five percent", "35%"),
    ("one point two percent", "1.2%"),
    ("one point eight percent", "1.8%"),
    ("minus twelve point seven percent", "-12.7%"),
    ("plus three point three percent", "+3.3%"),
]

def normalize(t):
    for a, b in NORM:
        t = t.replace(a, b)
    return t

def fmt(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

src = (HERE / "make_narration.py").read_text()
m = re.search(r"BLOCKS = \[(.*?)\n\]", src, re.S)
blocks = re.findall(r'\("(\w+)",\s+"(.*?)"\)', m.group(1))
tl = json.loads(re.search(r"const TIMELINE = (\[.*?\]);",
    (HERE / "episode_timeline.js").read_text()).group(1))
assert len(blocks) == len(tl) == 10, (len(blocks), len(tl))

cues = []
for (name, text), entry in zip(blocks, tl):
    text = normalize(text)
    words = text.split()
    total, i = len(words), 0
    start, dur = entry["start"], entry["dur"]
    while i < total:
        chunk = words[i:i + 10]
        if 0 < total - (i + len(chunk)) < 4:
            chunk = words[i:]
        cues.append((start + dur * i / total, start + dur * (i + len(chunk)) / total,
                     " ".join(chunk)))
        i += len(chunk)

with open(HERE.parent / "ep03-captions-en.srt", "w") as f:
    for i, (s, e, t) in enumerate(cues, 1):
        words, lines, cur = t.split(), [], ""
        for w in words:
            if len(cur) + 1 + len(w) > 42 and cur:
                lines.append(cur); cur = w
            else:
                cur = (cur + " " + w).strip()
        lines.append(cur)
        f.write(f"{i}\n{fmt(s)} --> {fmt(e)}\n" + "\n".join(lines[:2]) + "\n\n")
print(f"ep03-captions-en.srt: {len(cues)} cues")
