"""
Episode 2 data prep - walk-forward vs whole-history regimes.

Reuses the exact same feature/k-means logic as regimes.py and
regimes_walkforward.py (random_state=42) so numbers match what was verified
live in chat. No network needed - reads the cached CSV.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

HERE = Path(__file__).resolve().parent
CSV = HERE.parent / "sp500_cache.csv"
BURN_IN = 500
REFIT_EVERY = 21

close = pd.read_csv(CSV, parse_dates=["Date"]).set_index("Date")["Close"].dropna()
ret = close.pct_change()
rv_21 = ret.rolling(21).std() * np.sqrt(252)
rv_5 = ret.rolling(5).std() * np.sqrt(252)
vol_trend = rv_5 - rv_21
feat = pd.DataFrame({"rv_21": rv_21, "vol_trend": vol_trend}).dropna()
X_all = feat[["rv_21", "vol_trend"]].values
n = len(feat)

# --- whole-history (Episode 1, lookahead-biased) labels ---
X_full = StandardScaler().fit_transform(X_all)
km_full = KMeans(n_clusters=3, n_init=10, random_state=42).fit(X_full)
order_full = pd.Series(X_all[:, 0]).groupby(km_full.labels_).mean().sort_values().index
remap_full = {old: new for new, old in enumerate(order_full)}
whole_history = np.array([remap_full[r] for r in km_full.labels_])

# --- walk-forward (Episode 2, honest) labels ---
walk_forward = np.full(n, -1, dtype=int)
refit_points = list(range(BURN_IN, n, REFIT_EVERY))
for i, start in enumerate(refit_points):
    X_train = X_all[:start]
    scaler = StandardScaler().fit(X_train)
    km = KMeans(n_clusters=3, n_init=10, random_state=42).fit(scaler.transform(X_train))
    order = pd.Series(X_train[:, 0]).groupby(km.labels_).mean().sort_values().index
    remap = {old: new for new, old in enumerate(order)}
    end = refit_points[i + 1] if i + 1 < len(refit_points) else n
    raw = km.predict(scaler.transform(X_all[start:end]))
    walk_forward[start:end] = [remap[r] for r in raw]

has_signal = walk_forward >= 0
agreement = float((walk_forward[has_signal] == whole_history[has_signal]).mean())

# naive short-vol P&L, walk-forward regimes only
theta, buffer = 0.0008, 0.015
pnl = theta - (ret.abs() - buffer).clip(lower=0)
df = pd.DataFrame({"close": close, "pnl": pnl}).reindex(feat.index)
df["wf_regime"] = walk_forward
wf_stats = {}
for r, g in df[df["wf_regime"] >= 0].groupby("wf_regime"):
    wf_stats[int(r)] = {
        "rv_21": round(float(feat.loc[g.index, "rv_21"].mean()) * 100, 1),
        "pnl_bps": round(float(g["pnl"].mean()) * 10000, 1),
        "days": int(len(g)),
        "pct": round(100 * len(g) / has_signal.sum()),
    }

dates = feat.index
close_aligned = close.reindex(dates)

yearticks, seen = [], set()
for i, d in enumerate(dates):
    if d.year not in seen:
        seen.add(d.year)
        yearticks.append({"i": i, "year": int(d.year)})

crises = {"2011-08-08": "2011 · EU debt", "2018-02-05": "2018 · Volmageddon",
          "2020-03-16": "2020 · COVID crash", "2022-06-13": "2022 · rate shock"}
markers = []
for d, label in crises.items():
    pos = int(dates.get_indexer([pd.Timestamp(d)], method="nearest")[0])
    markers.append({"i": pos, "label": label, "caught": bool(walk_forward[pos] >= 1) if walk_forward[pos] >= 0 else None})

first_signal_i = int(refit_points[0])

data = {
    "start": str(dates[0].date()), "end": str(dates[-1].date()), "n": int(n),
    "close": [round(float(c), 1) for c in close_aligned],
    "whole_history": [int(r) for r in whole_history],
    "walk_forward": [int(r) for r in walk_forward],   # -1 = no signal yet (burn-in)
    "first_signal_i": first_signal_i,
    "first_signal_date": str(dates[first_signal_i].date()),
    "yearticks": yearticks,
    "markers": markers,
    "agreement_pct": round(agreement * 100, 1),
    "wf_stats": wf_stats,
}

(HERE / "data.js").write_text("const REGIME_DATA = " + json.dumps(data, separators=(",", ":")) + ";\n")
print(f"wrote data.js ({n} days). agreement={data['agreement_pct']}%  first_signal={data['first_signal_date']}")
print("wf_stats:", json.dumps(wf_stats, indent=2))
