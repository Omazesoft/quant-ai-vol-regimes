"""
Regenerate the REAL vol-regime series from the cached S&P data and emit data.js
for the HyperFrames animation. Same feature + k-means logic as ../regimes.py
(random_state=42), so the regimes match Episode 1 exactly. No network needed.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

HERE = Path(__file__).resolve().parent
CSV = HERE.parent / "sp500_cache.csv"

close = pd.read_csv(CSV, parse_dates=["Date"]).set_index("Date")["Close"].dropna()
ret = close.pct_change()

# same features as regimes.py
rv_21 = ret.rolling(21).std() * np.sqrt(252)
rv_5 = ret.rolling(5).std() * np.sqrt(252)
vol_trend = rv_5 - rv_21
feat = pd.DataFrame({"rv_21": rv_21, "vol_trend": vol_trend}).dropna()

X = StandardScaler().fit_transform(feat.values)
km = KMeans(n_clusters=3, n_init=10, random_state=42).fit(X)
feat = feat.assign(regime=km.labels_)

# relabel 0 = calmest ... 2 = stormiest
order = feat.groupby("regime")["rv_21"].mean().sort_values().index
remap = {old: i for i, old in enumerate(order)}
feat["regime"] = feat["regime"].map(remap)

# naive short-vol proxy P&L (same params as regimes.py) - for the per-regime story
theta, buffer = 0.0008, 0.015
pnl = theta - (ret.abs() - buffer).clip(lower=0)

df = pd.DataFrame({"close": close, "rv_21": rv_21, "vol_trend": vol_trend,
                   "pnl": pnl}).join(feat["regime"]).dropna()
df["regime"] = df["regime"].astype(int)
dates = df.index

# regime summary stats
stats = {}
for r, g in df.groupby("regime"):
    stats[int(r)] = {
        "rv_21": round(float(g["rv_21"].mean()) * 100, 1),      # % annualized
        "vol_trend": round(float(g["vol_trend"].mean()) * 100, 2),
        "pnl_bps": round(float(g["pnl"].mean()) * 10000, 1),     # daily P&L, bps
        "days": int(len(g)),
        "pct": round(100 * len(g) / len(df)),
    }

# year ticks for the x-axis
yearticks = []
seen = set()
for i, d in enumerate(dates):
    if d.year not in seen:
        seen.add(d.year)
        yearticks.append({"i": i, "year": int(d.year)})

# crisis markers - nearest trading day to each
crises = {"2011-08-08": "2011  ·  EU debt", "2018-02-05": "2018  ·  Volmageddon",
          "2020-03-16": "2020  ·  COVID crash", "2022-06-13": "2022  ·  rate shock"}
markers = []
for d, label in crises.items():
    pos = int(dates.get_indexer([pd.Timestamp(d)], method="nearest")[0])
    markers.append({"i": pos, "label": label})

data = {
    "start": str(dates[0].date()),
    "end": str(dates[-1].date()),
    "n": int(len(df)),
    "close": [round(float(c), 1) for c in df["close"]],
    "regime": [int(r) for r in df["regime"]],
    "yearticks": yearticks,
    "markers": markers,
    "stats": stats,
}

(HERE / "data.js").write_text("const REGIME_DATA = " + json.dumps(data, separators=(",", ":")) + ";\n")

print(f"wrote data.js  ({data['n']} days, {data['start']} to {data['end']})")
print("regime stats (0=calm .. 2=stormy):")
for r, s in stats.items():
    print(f"  R{r}: rv21={s['rv_21']}%  vol_trend={s['vol_trend']}%  "
          f"pnl={s['pnl_bps']}bps/day  {s['pct']}% of days")
