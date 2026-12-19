"""Break-even capex layer (v0.2.0). Reads results/value_by_scenario.csv; no LP re-run.

All financial parameters are ASSUMED (docs/assumptions.md A13-A16). Outputs
results/breakeven_capex.csv and results/breakeven_capex_summary.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from epmbess.finance import breakeven_capex_eur_per_kwh  # noqa: E402

RES = ROOT / "results"
ANN = 365 / 304                       # labelled scaling, as in the base results (A11)
RATES = [0.06, 0.08, 0.10]            # ASSUMED real WACC grid
FADES = [0.0, 0.02, 0.03]             # ASSUMED usable-capacity fade per year, no augmentation
LIFE = 15                             # ASSUMED economic life, years
FOM = 10.0                            # ASSUMED fixed O&M, EUR/kW/yr
BASE = dict(rate=0.08, fade=0.02)
SIGNALS = ["actual", "ens_nb", "ens", "ols_drivers_rolling", "naive_d1", "stack_C3_exante", "stack_M0_exante"]


def main() -> None:
    v = pd.read_csv(RES / "value_by_scenario.csv")
    v = v[v.period == "full"]
    rows = []
    for _, r in v.iterrows():
        annual = r.realised_eur_per_mw * ANN
        implied = r.implied_eur_per_mw * ANN
        for rate in RATES:
            for fade in FADES:
                rows.append(dict(duration_h=r.duration_h, signal=r.signal, rate=rate, fade=fade, life_yr=LIFE,
                                 fom_eur_kw_yr=FOM, annual_realised_eur_per_mw=annual,
                                 breakeven_realised_eur_kwh=breakeven_capex_eur_per_kwh(annual, r.duration_h, rate, LIFE, fade, FOM),
                                 breakeven_implied_eur_kwh=breakeven_capex_eur_per_kwh(implied, r.duration_h, rate, LIFE, fade, FOM)))
    out = pd.DataFrame(rows)
    out.to_csv(RES / "breakeven_capex.csv", index=False, float_format="%.3f")
    b = out[(out.rate == BASE["rate"]) & (out.fade == BASE["fade"]) & out.signal.isin(SIGNALS)]
    summ = {"assumptions": {"rates": RATES, "fades": FADES, "life_yr": LIFE, "fom_eur_kw_yr": FOM,
                            "annualisation": ANN, "base": BASE},
            "base_case": b[["duration_h", "signal", "annual_realised_eur_per_mw", "breakeven_realised_eur_kwh",
                            "breakeven_implied_eur_kwh"]].round(1).to_dict(orient="records"),
            "pf_2h_range_eur_kwh": [float(out[(out.signal == "actual") & (out.duration_h == 2)].breakeven_realised_eur_kwh.min()),
                                    float(out[(out.signal == "actual") & (out.duration_h == 2)].breakeven_realised_eur_kwh.max())]}
    (RES / "breakeven_capex_summary.json").write_text(json.dumps(summ, indent=2))
    print(b.pivot(index="signal", columns="duration_h", values="breakeven_realised_eur_kwh").round(0))
    print(b.pivot(index="signal", columns="duration_h", values="breakeven_implied_eur_kwh").round(0))
    print(summ["pf_2h_range_eur_kwh"])


if __name__ == "__main__":
    main()
