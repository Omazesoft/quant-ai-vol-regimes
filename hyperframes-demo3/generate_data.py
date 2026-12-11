"""
Episode 3 data prep - costs, slippage and sizing, from ep3_results.json.

No computation here: regimes_ep3_costs.py does all the analysis. This file
only reshapes its output into data.js for episode.html, and derives the year
ticks for the equity-curve chart.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE.parent / "ep3_results.json"

res = json.loads(RES.read_text())
meta = res["meta"]

# year ticks from the always-on equity curve dates
eq_dates = [p[0] for p in res["variants"]["always"]["equity_net_base"]]
yearticks, seen = [], set()
for i, d in enumerate(eq_dates):
    y = int(d[:4])
    if y not in seen:
        seen.add(y)
        yearticks.append({"i": i, "year": y})

# sensitivity table: net CAGR / Sharpe per variant per cost level
sensitivity = {}
for name, v in res["variants"].items():
    sensitivity[name] = {
        cost: {"cagr_pct": m["cagr_pct"], "sharpe": m["sharpe"],
               "max_drawdown_pct": m["max_drawdown_pct"],
               "cost_drag_bps_per_year": m["cost_drag_bps_per_year"]}
        for cost, m in v["net_by_cost"].items()
    }

data = {
    "meta": meta,
    "agreement_pct": res["agreement_pct"],
    "first_signal_date": meta["first_signal_date"],
    "per_regime": res["per_regime_gross_bps"],
    "always_gross_unlagged": res["always_gross_unlagged"],
    "always_gross_lagged": res["always_gross_lagged"],
    "variants": {
        name: {"gross": v["gross_lagged"],
               "net_base": v["net_by_cost"][str(meta["base_cost_bps"])],
               "equity": v["equity_net_base"]}
        for name, v in res["variants"].items()
    },
    "sensitivity": sensitivity,
    "stress_tests": res["stress_tests"],
    "stress_cagr_range_pct": res["stress_cagr_range_pct"],
    "lag_by_variant": res.get("lag_by_variant", {}),
    "yearticks": yearticks,
}

(HERE / "data.js").write_text(
    "const EP3_DATA = " + json.dumps(data, separators=(",", ":")) + ";\n")
print(f"wrote data.js from {RES.name} "
      f"(data {meta['data_start']} -> {meta['data_end']}, source {meta['data_source']})")
for name, v in res["variants"].items():
    b = v["net_by_cost"][str(meta["base_cost_bps"])]
    print(f"  {name}: net CAGR {b['cagr_pct']}% Sharpe {b['sharpe']} "
          f"MDD {b['max_drawdown_pct']}% drag {b['cost_drag_bps_per_year']} bps/yr")
