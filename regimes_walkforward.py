"""
Project 1, Episode 2 - Killing the lookahead bias.

Episode 1 fit k-means ONCE on the whole history, so every day's regime label
used information from the future. That's fine for understanding the past, but
you couldn't have traded on it live.

This script fixes that: an EXPANDING WINDOW walk-forward signal. At each
monthly refit point, it fits k-means using ONLY data available up to that day
- never a single row from the future - then classifies days forward until the
next refit. This is what a real-time signal would actually have looked like.

The question this episode answers: does Episode 1's finding - "it's not how
high volatility is, it's how fast it's rising" - survive a fair, no-peeking
test? Or was it an artifact of hindsight?
"""
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

close = pd.read_csv("sp500_cache.csv", parse_dates=["Date"]).set_index("Date")["Close"].dropna()
ret = close.pct_change()

rv_21 = ret.rolling(21).std() * np.sqrt(252)
rv_5 = ret.rolling(5).std() * np.sqrt(252)
vol_trend = rv_5 - rv_21
feat = pd.DataFrame({"rv_21": rv_21, "vol_trend": vol_trend}).dropna()

BURN_IN = 500       # ~2 years before the first fit - can't classify what you can't yet model
REFIT_EVERY = 21    # refit monthly, like a real desk would, not daily

n = len(feat)
labels = np.full(n, -1, dtype=int)
X_all = feat[["rv_21", "vol_trend"]].values

refit_points = list(range(BURN_IN, n, REFIT_EVERY))
print(f"{len(refit_points)} refits, first at day {BURN_IN} ({feat.index[BURN_IN].date()})")

for i, start in enumerate(refit_points):
    # Fit using ONLY data up to `start` - the walk-forward guarantee.
    X_train = X_all[:start]
    scaler = StandardScaler().fit(X_train)
    km = KMeans(n_clusters=3, n_init=10, random_state=42).fit(scaler.transform(X_train))

    # Order this fit's 3 clusters by severity (0=calmest..2=stormiest) using
    # only the training data, so labels stay interpretable across refits.
    train_labels = km.labels_
    order = pd.Series(X_train[:, 0]).groupby(train_labels).mean().sort_values().index
    remap = {old: new for new, old in enumerate(order)}

    # Classify forward: this refit governs [start, next_start) - real days,
    # none of which existed when the model was fit.
    end = refit_points[i + 1] if i + 1 < len(refit_points) else n
    X_apply = scaler.transform(X_all[start:end])
    raw = km.predict(X_apply)
    labels[start:end] = [remap[r] for r in raw]

# Days before the first refit have no walk-forward label - drop them, same as
# any other burn-in period in a real backtest.
mask = labels >= 0
feat = feat.iloc[mask.nonzero()[0]] if False else feat[mask]
labels = labels[mask]
feat = feat.assign(regime=labels)

print("\nWalk-forward regime profile (0=calm .. 2=stormy):")
print(feat.groupby("regime")[["rv_21", "vol_trend"]].mean())

theta, buffer = 0.0008, 0.015
df = pd.DataFrame({"ret": ret}).join(feat["regime"]).dropna()
df["shortvol_pnl"] = theta - (df["ret"].abs() - buffer).clip(lower=0)
summary = df.groupby("regime")["shortvol_pnl"].agg(mean_daily="mean", volatility="std", days="count")
print("\nWalk-forward short-vol P&L by regime:")
print(summary)

# --- Compare to Episode 1's whole-history (lookahead-biased) labels ---
feat_all = pd.DataFrame({"rv_21": rv_21, "vol_trend": vol_trend}).dropna()
X_all2 = feat_all[["rv_21", "vol_trend"]].values
X_full2 = StandardScaler().fit_transform(X_all2)
km_full2 = KMeans(n_clusters=3, n_init=10, random_state=42).fit(X_full2)
order_full2 = pd.Series(X_all2[:, 0]).groupby(km_full2.labels_).mean().sort_values().index
remap_full2 = {old: new for new, old in enumerate(order_full2)}
full_regime = pd.Series([remap_full2[r] for r in km_full2.labels_], index=feat_all.index)

compare = pd.DataFrame({"walk_forward": feat["regime"], "whole_history": full_regime}).dropna()
agree = (compare["walk_forward"] == compare["whole_history"]).mean()
print(f"\nAgreement between walk-forward and whole-history labels: {agree*100:.1f}% of days")

crises = {"2011-08-08": "2011 EU debt", "2018-02-05": "2018 Volmageddon",
          "2020-03-16": "2020 COVID crash", "2022-06-13": "2022 rate shock"}
print("\nDid the walk-forward signal still catch each crisis (regime>=1 within 5 days)?")
for d, label in crises.items():
    idx = compare.index.get_indexer([pd.Timestamp(d)], method="nearest")[0]
    window = compare["walk_forward"].iloc[max(0, idx - 5):idx + 5]
    caught = (window >= 1).any()
    print(f"  {label}: {'YES' if caught else 'no'}")

feat.to_csv("walkforward_output.csv")
print("\nSaved walkforward_output.csv")
