"""
Quant AI Lab, Episode 3 - "Can you actually trade the regimes?"

Takes the Episode 2 walk-forward regime signal (monthly refit, 2-year burn-in,
past data only) and asks the question Episode 2 left open: what happens when
you add the things a real backtest needs - transaction costs, slippage, and
position sizing - and express the result as returns on capital?

HONESTY RULES FOR THIS FILE
  * Real S&P 500 data only. yfinance first; if that fails, the repo's cached
    CSV (real data, printed with its date range). NEVER synthetic data, and
    never a silent fallback - the data source is printed at the top.
  * Positions are lagged one day: the size decided at the close of day t-1 is
    the position held during day t. A signal you only know at the close cannot
    be traded at that same close. Episode 2's per-regime P&L table was same-day
    (a teaching simplification); this file reports both, so the cost of the
    one-day implementation lag is visible instead of hidden.
  * Friction is charged on every change in position, proportional to the amount
    traded. No free rebalancing. Slippage applies on flip days only.
  * The conclusion follows the numbers. If costs kill the edge, the episode
    says so. That IS the story.

FRICTION ASSUMPTIONS (stated plainly, sensitivity shown)
  * Transaction cost: 3 bps base case per unit of notional traded, with 0 and
    10 bps shown. 3 bps is a small-trader all-in commission + fees allowance
    for S&P 500 index exposure (e.g. an ETF or e-mini); 10 bps is the
    expensive / illiquid end. The proxy itself is a teaching construct, so the
    point is the sensitivity, not the exact level.
  * Slippage: 2 bps per unit of notional traded, charged only on flip days
    (|change in position| >= 0.10). Justification: a small trader crossing a
    ~1 bp S&P 500 spread plus a small market-impact allowance on days the
    position actually moves; small daily sizing tweaks do not pay it. The
    no-slippage case is the 0 bps cost column's gross comparison, not a
    separate run - costs and slippage are always shown together except in the
    explicitly labelled gross figures.
  * Position sizing variants:
      (a) always-on: full size whenever a signal exists (Episode 2's proxy).
      (b) regime-scaled: calm 1.0, spike/medium 0.5, stormy 0.0.
      (c) vol-targeted: size = min(1, 12% / yesterday's 21-day realized vol),
          so exposure falls as realized vol rises. Uses yesterday's vol, so it
          is point-in-time.

Run:  python regimes_ep3_costs.py
Writes: ep3_results.json (all numbers + downsampled equity curves for video)
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE / "ep3_results.json"

THETA = 0.0008          # premium the short-vol proxy collects per day, per unit
BUFFER = 0.015          # safe for daily moves under ~1.5% (like a short strangle)
SLIP_BPS = 2.0          # slippage on flip days, per unit of notional traded
COST_GRID_BPS = [0.0, 3.0, 10.0]
BASE_COST_BPS = 3.0
TARGET_VOL = 0.12       # vol-targeted sizing: 12% annualized target
FLIP_MIN = 0.10         # |change in position| at/above this counts as a flip day
BURN_IN = 500           # ~2 years, same as Episode 2
REFIT_EVERY = 21        # monthly, same as Episode 2


def load_prices():
    """Real data only. yfinance first; cached CSV (real data) if that fails.
    Raises if neither works. Never synthesizes prices."""
    try:
        import yfinance as yf
        df = yf.download("^GSPC", start="2010-01-01", auto_adjust=True, progress=False)
        c = df["Close"]
        if isinstance(c, pd.DataFrame):
            c = c.iloc[:, 0]
        close = c.dropna()
        if len(close) > 1000:
            print(f"DATA: yfinance ^GSPC, {len(close)} rows, "
                  f"{close.index[0].date()} -> {close.index[-1].date()}")
            return close, "yfinance"
        raise RuntimeError("too few rows returned")
    except Exception as e:
        print(f"DATA: yfinance failed ({e}); using cached real data sp500_cache.csv")
        cache = HERE / "sp500_cache.csv"
        close = pd.read_csv(cache, parse_dates=["Date"]).set_index("Date")["Close"].dropna()
        if len(close) < 1000:
            raise RuntimeError("cached data too short; refusing to continue")
        print(f"DATA: cache (real S&P 500), {len(close)} rows, "
              f"{close.index[0].date()} -> {close.index[-1].date()}")
        return close, "sp500_cache.csv"


def build_features(close):
    ret = close.pct_change()
    rv_21 = ret.rolling(21).std() * np.sqrt(252)   # 1-month realized vol, annualized
    rv_5 = ret.rolling(5).std() * np.sqrt(252)     # 1-week realized vol
    vol_trend = rv_5 - rv_21
    feat = pd.DataFrame({"rv_21": rv_21, "vol_trend": vol_trend}).dropna()
    return ret, feat


def proxy_pnl(ret, index, theta=THETA, buffer=BUFFER):
    """Naive short-vol proxy P&L per unit of exposure, same as Episodes 1-2."""
    pnl = theta - (ret.abs() - buffer).clip(lower=0)
    return pnl.reindex(index)


def whole_history_labels(feat):
    """Episode 1 labels: k-means fit once on the whole history (lookahead)."""
    from sklearn.preprocessing import StandardScaler
    from sklearn.cluster import KMeans
    X = feat[["rv_21", "vol_trend"]].values
    km = KMeans(n_clusters=3, n_init=10, random_state=42).fit(
        StandardScaler().fit_transform(X))
    order = pd.Series(X[:, 0]).groupby(km.labels_).mean().sort_values().index
    remap = {old: new for new, old in enumerate(order)}
    return np.array([remap[r] for r in km.labels_])


def walk_forward_labels(feat, burn_in=BURN_IN, refit_every=REFIT_EVERY):
    """Episode 2 labels: expanding-window refits, past data only."""
    from sklearn.preprocessing import StandardScaler
    from sklearn.cluster import KMeans
    X = feat[["rv_21", "vol_trend"]].values
    n = len(feat)
    labels = np.full(n, -1, dtype=int)
    points = list(range(burn_in, n, refit_every))
    for i, start in enumerate(points):
        X_train = X[:start]
        scaler = StandardScaler().fit(X_train)
        km = KMeans(n_clusters=3, n_init=10, random_state=42).fit(
            scaler.transform(X_train))
        order = pd.Series(X_train[:, 0]).groupby(km.labels_).mean().sort_values().index
        remap = {old: new for new, old in enumerate(order)}
        end = points[i + 1] if i + 1 < len(points) else n
        raw = km.predict(scaler.transform(X[start:end]))
        labels[start:end] = [remap[r] for r in raw]
    return labels, points


def size_series(labels, rv_21_values, variant):
    """Desired position size decided at each day's close (0..1)."""
    s = np.zeros(len(labels), dtype=float)
    sig = labels >= 0
    if variant == "always":
        s[sig] = 1.0
    elif variant == "regime":
        s[sig] = np.where(labels[sig] == 0, 1.0,
                          np.where(labels[sig] == 1, 0.5, 0.0))
    elif variant == "voltarget":
        # yesterday's realized vol -> point-in-time sizing
        rv_lag = np.concatenate([[np.nan], rv_21_values[:-1]])
        s[sig] = np.minimum(1.0, TARGET_VOL / rv_lag[sig])
    else:
        raise ValueError(variant)
    s[~np.isfinite(s)] = 0.0
    return s


def backtest(pnl_values, size, cost_bps, slip_bps=SLIP_BPS):
    """Daily returns on capital. Position held on day t is the size decided at
    the close of day t-1 (one-day implementation lag). Friction is charged on
    the notional actually traded that day; slippage only on flip days."""
    pos = np.concatenate([[0.0], size[:-1]])          # held during day t
    prev_pos = np.concatenate([[0.0], pos[:-1]])
    trade = np.abs(pos - prev_pos)                    # notional traded on day t
    cost = trade * (cost_bps / 10000.0)
    flip = trade >= FLIP_MIN
    slip = np.where(flip, trade * (slip_bps / 10000.0), 0.0)
    r = pos * pnl_values - cost - slip
    return r, {"trade": trade, "cost": cost, "slip": slip, "pos": pos,
               "flip_days": int(flip.sum())}


def metrics(r):
    """Return statistics for a daily-return series (already sliced to the
    tradable period)."""
    r = np.asarray(r, dtype=float)
    eq = np.cumprod(1.0 + r)
    years = len(r) / 252.0
    total = float(eq[-1] - 1.0)
    cagr = float(eq[-1] ** (1.0 / years) - 1.0) if eq[-1] > 0 else float("nan")
    vol = float(r.std(ddof=1))
    sharpe = float(r.mean() / vol * np.sqrt(252.0)) if vol > 0 else float("nan")
    peak = np.maximum.accumulate(eq)
    mdd = float(np.min(eq / peak - 1.0))
    return {"n_days": int(len(r)), "years": round(years, 2),
            "total_return_pct": round(total * 100, 2),
            "cagr_pct": round(cagr * 100, 2),
            "sharpe": round(sharpe, 2),
            "max_drawdown_pct": round(mdd * 100, 2),
            "equity_end": round(float(eq[-1]), 4)}


def downsample(dates, equity, max_points=500):
    n = len(equity)
    step = max(1, n // max_points)
    idx = list(range(0, n, step))
    if idx[-1] != n - 1:
        idx.append(n - 1)
    return [[str(dates[i].date()), round(float(equity[i]), 4)] for i in idx]


def headline_net(labels, pnl_values, rv_21_values):
    """Always-on variant, base costs, lagged - the headline tradable number."""
    size = size_series(labels, rv_21_values, "always")
    r_net, _ = backtest(pnl_values, size, BASE_COST_BPS, SLIP_BPS)
    f = int(np.argmax(labels >= 0))
    return metrics(r_net[f:])


def main():
    close, source = load_prices()
    ret, feat = build_features(close)
    df = feat.join(proxy_pnl(ret, feat.index).rename("pnl")).dropna()
    print(f"features: {len(df)} days, {df.index[0].date()} -> {df.index[-1].date()}")

    labels, points = walk_forward_labels(df)
    whole = whole_history_labels(df)
    sig = labels >= 0
    first = int(np.argmax(sig))
    agreement = float((labels[sig] == whole[sig]).mean())
    print(f"walk-forward: {len(points)} refits, first signal "
          f"{df.index[first].date()}, agreement with hindsight labels "
          f"{agreement * 100:.1f}%")

    crises = {"2011-08-08": "2011 EU debt", "2018-02-05": "2018 Volmageddon",
              "2020-03-16": "2020 COVID crash", "2022-06-13": "2022 rate shock"}
    crisis_out = {}
    for d, label in crises.items():
        idx = df.index.get_indexer([pd.Timestamp(d)], method="nearest")[0]
        window = labels[max(0, idx - 5):idx + 5]
        crisis_out[label] = bool((window >= 1).any())
    print("crisis catch (regime>=1 within 5 days):", crisis_out)

    # --- per-regime gross proxy P&L, Episode 2 style (same-day label) ---
    per_regime = {}
    for r in (0, 1, 2):
        g = df["pnl"].values[labels == r]
        per_regime[str(r)] = {"mean_bps_per_day": round(float(g.mean()) * 10000, 1),
                              "days": int(len(g))}
    print("per-regime gross proxy P&L (bps/day, same-day label, Ep 2 style):",
          per_regime)

    # --- implementation-lag check: always-on gross, unlagged vs lagged ---
    pnl_v = df["pnl"].values
    size_a = size_series(labels, df["rv_21"].values, "always")
    r_unlag = size_a * pnl_v
    unlag = metrics(r_unlag[first:])
    r_lag_gross, _ = backtest(pnl_v, size_a, 0.0, 0.0)
    lag = metrics(r_lag_gross[first:])
    print(f"always-on GROSS: unlagged CAGR {unlag['cagr_pct']}% Sharpe "
          f"{unlag['sharpe']} | lagged 1 day CAGR {lag['cagr_pct']}% Sharpe "
          f"{lag['sharpe']}  (the lag alone costs "
          f"{unlag['cagr_pct'] - lag['cagr_pct']:.1f}pp of CAGR)")

    # --- the three sizing variants x the cost grid ---
    variants = {}
    for name in ("always", "regime", "voltarget"):
        size = size_series(labels, df["rv_21"].values, name)
        r_gross, _ = backtest(pnl_v, size, 0.0, 0.0)
        gross = metrics(r_gross[first:])
        net_by_cost = {}
        equity_base = None
        for cb in COST_GRID_BPS:
            r_net, det = backtest(pnl_v, size, cb, SLIP_BPS)
            sl = r_net[first:]
            m = metrics(sl)
            yrs = len(sl) / 252.0
            drag = float((det["cost"] + det["slip"])[first:].sum() / yrs * 10000)
            flips = float((det["trade"][first:] >= FLIP_MIN).sum() / yrs)
            turnover = float(det["trade"][first:].sum() / yrs)
            net_by_cost[str(cb)] = {
                **m, "cost_drag_bps_per_year": round(drag, 1),
                "flip_days_per_year": round(flips, 1),
                "turnover_per_year": round(turnover, 2)}
            if cb == BASE_COST_BPS:
                equity_base = downsample(df.index[first:],
                                         np.cumprod(1.0 + sl))
        variants[name] = {"gross_lagged": gross, "net_by_cost": net_by_cost,
                          "equity_net_base": equity_base}
        b = net_by_cost[str(BASE_COST_BPS)]
        print(f"[{name}] gross CAGR {gross['cagr_pct']}% Sharpe {gross['sharpe']} "
              f"| net @{BASE_COST_BPS}bps+slip CAGR {b['cagr_pct']}% Sharpe "
              f"{b['sharpe']} MDD {b['max_drawdown_pct']}% | cost drag "
              f"{b['cost_drag_bps_per_year']} bps/yr | flips "
              f"{b['flip_days_per_year']}/yr")

    # --- stress tests: how much does the headline move? ---
    stress = []
    base_m = headline_net(labels, pnl_v, df["rv_21"].values)
    stress.append({"config": "base: monthly refit, 2y burn-in, theta 0.0008, buffer 0.015",
                   "cagr_pct": base_m["cagr_pct"], "sharpe": base_m["sharpe"],
                   "total_return_pct": base_m["total_return_pct"],
                   "max_drawdown_pct": base_m["max_drawdown_pct"]})
    for refit in (63,):
        lab, _ = walk_forward_labels(df, BURN_IN, refit)
        m = headline_net(lab, pnl_v, df["rv_21"].values)
        stress.append({"config": f"refit quarterly ({refit}d)",
                       "cagr_pct": m["cagr_pct"], "sharpe": m["sharpe"],
                       "total_return_pct": m["total_return_pct"],
                       "max_drawdown_pct": m["max_drawdown_pct"]})
    for burn in (252, 756):
        lab, _ = walk_forward_labels(df, burn, REFIT_EVERY)
        m = headline_net(lab, pnl_v, df["rv_21"].values)
        stress.append({"config": f"burn-in {burn}d (~{burn // 252}y)",
                       "cagr_pct": m["cagr_pct"], "sharpe": m["sharpe"],
                       "total_return_pct": m["total_return_pct"],
                       "max_drawdown_pct": m["max_drawdown_pct"]})
    for th in (0.0006, 0.0010):
        pnl2 = proxy_pnl(ret, df.index, theta=th).values
        m = headline_net(labels, pnl2, df["rv_21"].values)
        stress.append({"config": f"theta {th} (premium/day)",
                       "cagr_pct": m["cagr_pct"], "sharpe": m["sharpe"],
                       "total_return_pct": m["total_return_pct"],
                       "max_drawdown_pct": m["max_drawdown_pct"]})
    for buf in (0.012, 0.018):
        pnl2 = proxy_pnl(ret, df.index, buffer=buf).values
        m = headline_net(labels, pnl2, df["rv_21"].values)
        stress.append({"config": f"buffer {buf} (safe daily move)",
                       "cagr_pct": m["cagr_pct"], "sharpe": m["sharpe"],
                       "total_return_pct": m["total_return_pct"],
                       "max_drawdown_pct": m["max_drawdown_pct"]})
    cagrs = [s["cagr_pct"] for s in stress]
    print("\nSTRESS TESTS (always-on, net @3bps+2bps slip, lagged):")
    for s in stress:
        print(f"  {s['config']:<55} CAGR {s['cagr_pct']:>6}%  Sharpe {s['sharpe']:>5}  "
              f"MDD {s['max_drawdown_pct']}%")
    print(f"  headline CAGR range across stress configs: {min(cagrs):.1f}% to "
          f"{max(cagrs):.1f}%  (spread {max(cagrs) - min(cagrs):.1f}pp)")

    results = {
        "meta": {"data_source": source,
                 "data_start": str(close.index[0].date()),
                 "data_end": str(close.index[-1].date()),
                 "data_rows": int(len(close)),
                 "feature_days": int(len(df)),
                 "first_signal_date": str(df.index[first].date()),
                 "burn_in": BURN_IN, "refit_every": REFIT_EVERY,
                 "theta": THETA, "buffer": BUFFER, "slip_bps": SLIP_BPS,
                 "base_cost_bps": BASE_COST_BPS, "target_vol": TARGET_VOL,
                 "flip_min": FLIP_MIN},
        "agreement_pct": round(agreement * 100, 1),
        "crisis_catch": crisis_out,
        "per_regime_gross_bps": per_regime,
        "always_gross_unlagged": unlag,
        "always_gross_lagged": lag,
        "variants": variants,
        "stress_tests": stress,
        "stress_cagr_range_pct": [round(min(cagrs), 1), round(max(cagrs), 1)],
    }
    OUT.write_text(json.dumps(results, indent=2))
    print(f"\nwrote {OUT}")
    print("\nNARRATION INPUTS (fill the script from these, do not invent others):")
    print(f"  agreement={agreement * 100:.1f}%  first_signal={df.index[first].date()}")
    for name, v in variants.items():
        b = v["net_by_cost"][str(BASE_COST_BPS)]
        print(f"  {name}: gross CAGR {v['gross_lagged']['cagr_pct']}% / "
              f"net CAGR {b['cagr_pct']}% / Sharpe {b['sharpe']} / "
              f"MDD {b['max_drawdown_pct']}% / drag {b['cost_drag_bps_per_year']} bps/yr")


if __name__ == "__main__":
    main()
