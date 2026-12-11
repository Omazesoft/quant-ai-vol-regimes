#!/usr/bin/env python3
"""Supplementary Ep 3 numbers: implementation-lag cost for the two sizing
variants (regime-scaled, vol-targeted), same data and functions as
regimes_ep3_costs.py. The main script only computed the lag for always-on
(which never trades, so the lag is 0.0pp). Appends to ep3_results.json as
lag_by_variant so the narration still comes from the results file."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import regimes_ep3_costs as ep3

close, source = ep3.load_prices()
ret, feat = ep3.build_features(close)
df = feat.join(ep3.proxy_pnl(ret, feat.index).rename("pnl")).dropna()
labels, points = ep3.walk_forward_labels(df)
first = int((labels >= 0).argmax())
pnl_v = df["pnl"].values

out = {}
for name in ("regime", "voltarget"):
    size = ep3.size_series(labels, df["rv_21"].values, name)
    unlag = ep3.metrics((size * pnl_v)[first:])
    r_lag, _ = ep3.backtest(pnl_v, size, 0.0, 0.0)
    lag = ep3.metrics(r_lag[first:])
    out[name] = {
        "gross_unlagged_cagr_pct": unlag["cagr_pct"],
        "gross_unlagged_sharpe": unlag["sharpe"],
        "gross_lagged_cagr_pct": lag["cagr_pct"],
        "gross_lagged_sharpe": lag["sharpe"],
        "lag_cost_pp": round(unlag["cagr_pct"] - lag["cagr_pct"], 2),
    }
    print(f"{name}: unlagged CAGR {unlag['cagr_pct']}% Sharpe {unlag['sharpe']} | "
          f"lagged CAGR {lag['cagr_pct']}% Sharpe {lag['sharpe']} | "
          f"lag costs {out[name]['lag_cost_pp']}pp")

res_path = Path(__file__).resolve().parent / "ep3_results.json"
res = json.loads(res_path.read_text())
res["lag_by_variant"] = out
res_path.write_text(json.dumps(res, indent=2))
print("appended lag_by_variant to", res_path)
