"""
Project 1 - Can a simple ML model find volatility regimes?
Quant x AI Lab - learning in public

Plain-English summary:
  1. Get daily S&P 500 prices (free).
  2. Build features that describe how volatile the market is right now.
  3. Let an unsupervised model (k-means) group days into regimes - no labels.
  4. See how a naive 'sell volatility' proxy fares in each regime.
  5. Plot the market colored by regime -> regimes.png

Read the [LESSON] comments - that is the actual learning.
"""

import numpy as np
import pandas as pd


def load_prices(start="2010-01-01"):
    """Try real S&P data; fall back to synthetic data if offline so the project
    always runs. [LESSON] Real work needs real data - the synthetic path is only
    so you can see the mechanics without an internet connection."""
    try:
        import yfinance as yf
        df = yf.download("^GSPC", start=start, auto_adjust=True, progress=False)
        close = df["Close"].dropna().squeeze()
        if len(close) > 100:
            print(f"Loaded {len(close)} days of real S&P 500 data.")
            return close
        raise RuntimeError("no data returned")
    except Exception as e:
        print(f"[offline fallback] using synthetic data ({e}).")
        rng = np.random.default_rng(42)
        n = 3000
        vol = np.zeros(n); vol[0] = 0.01
        for t in range(1, n):  # GARCH-like: volatility clusters, like real markets
            shock = rng.normal(0, 1)
            vol[t] = np.sqrt(2e-6 + 0.90 * vol[t-1]**2 + 0.08 * (vol[t-1]*shock)**2)
        rets = rng.normal(0.0003, 1, n) * vol
        price = 1000 * np.exp(np.cumsum(rets))
        idx = pd.bdate_range("2013-01-01", periods=n)
        return pd.Series(price, index=idx, name="Close")


# 1. Data
close = load_prices()
ret = close.pct_change()

# 2. Features: describe the current volatility environment
rv_21 = ret.rolling(21).std() * np.sqrt(252)   # 1-month realized vol, annualized
rv_5 = ret.rolling(5).std() * np.sqrt(252)     # 1-week realized vol
vol_trend = rv_5 - rv_21                        # short-term vol above its monthly level?
feat = pd.DataFrame({"rv_21": rv_21, "vol_trend": vol_trend}).dropna()

# [LESSON] Scale features before k-means. k-means measures distance, so a feature
# with a larger numeric range would dominate unless we standardize first.
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
X = StandardScaler().fit_transform(feat.values)

# 3. Cluster days into 3 regimes (unsupervised - we give it no labels)
km = KMeans(n_clusters=3, n_init=10, random_state=42).fit(X)
feat = feat.assign(regime=km.labels_)

# [LESSON] LOOKAHEAD BIAS: we fit on the ENTIRE history, so today's label used
# data from the future. Fine for understanding the past; NOT valid as a live
# signal. Project 2 fixes this with an expanding window - that is the next video.
# relabel so 0 = calmest ... 2 = stormiest (makes the output interpretable)

order = feat.groupby("regime")["rv_21"].mean().sort_values().index
remap = {old: i for i, old in enumerate(order)}
feat["regime"] = feat["regime"].map(remap)

print(feat.groupby("regime")[["rv_21", "vol_trend"]].mean())


# 4. Naive 'short volatility' proxy P&L (teaching proxy, NOT a real backtest):
# a premium seller earns a little each day but loses on big moves.
theta = 0.0008    # small premium the seller collects every day
buffer = 0.015    # the seller is safe for daily moves under ~1.5% (like a short strangle)
df = pd.DataFrame({"ret": ret}).join(feat["regime"]).dropna()
# keep the premium on small moves; lose the excess on big moves
df["shortvol_pnl"] = theta - (df["ret"].abs() - buffer).clip(lower=0)
summary = df.groupby("regime")["shortvol_pnl"].agg(mean_daily="mean", volatility="std", days="count")
print("\nNaive short-vol proxy - daily P&L by regime (0=calm, 2=stormy):")
print(summary)
print("\n[READ THIS] The average P&L flips negative in the stormy regime - that")
print("is the tail risk a single blended backtest number hides from you.")

# 5. Plot the market colored by discovered regime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
colors = {0: "#3FB950", 1: "#E0A83E", 2: "#E5484D"}
names = {0: "calm", 1: "medium", 2: "stormy"}
plot_df = pd.DataFrame({"Close": close}).join(feat["regime"]).dropna()
fig, ax = plt.subplots(figsize=(14, 6))
for r, c in colors.items():
    m = plot_df["regime"] == r
    ax.scatter(plot_df.index[m], plot_df["Close"][m], s=5, color=c, label=names[r])
ax.set_title("Market colored by discovered volatility regime")
ax.set_ylabel("Index level"); ax.legend(title="regime")
plt.tight_layout(); plt.savefig("regimes.png", dpi=120)
print("\nSaved regimes.png")
