"""EPM step 6: BESS arbitrage value of DE-LU 2026 under the lab's price scenarios.

Writes results/*.csv and results/summary.json. Single core, ~1-3 min, <300 MB RAM.
"""
from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from epmbess.evaluate import (block_bootstrap_ci, daily_rank_corr, run_days, top_share,  # noqa: E402
                              with_duration)
from epmbess.lp import Battery  # noqa: E402
from epmbess.scenarios import (EXANTE, H1, MODEL_WORLDS, load_native_2025_2026,  # noqa: E402
                               load_test_panel)

RES = ROOT / "results"
RES.mkdir(exist_ok=True)
BASE = Battery()
DURATIONS = [1.0, 2.0, 4.0]
ANN = 365.0 / 304.0  # test window 304 days -> per-year scaling (labelled)


def period_mask(days: pd.Series, period: str) -> pd.Series:
    if period == "full":
        return pd.Series(True, index=days.index)
    if period == "H1":
        return days <= pd.Timestamp(H1[1])
    return days > pd.Timestamp(H1[1])


def main() -> None:
    panel = load_test_panel()
    signals = ["actual", *EXANTE, *MODEL_WORLDS]
    rows = []
    for h in DURATIONS:
        bat = with_duration(BASE, h)
        for s in signals:
            r = run_days(panel, s, bat)
            r["duration_h"] = h
            rows.append(r)
            print(f"{h:.0f}h {s:24s} realised {r.realised_eur.sum():10.0f}", flush=True)
    daily = pd.concat(rows, ignore_index=True)
    daily.to_csv(RES / "daily_values.csv.gz", index=False, float_format="%.4f")

    # forecast accuracy context
    acc = {}
    for s in [*EXANTE, *MODEL_WORLDS]:
        err = panel[s] - panel["actual"]
        rc = daily_rank_corr(panel, s)
        for per in ["full", "H1", "H2"]:
            m = period_mask(panel["day"], per)
            md = period_mask(pd.Series(rc.index, index=rc.index), per)
            acc[(s, per)] = {"mae": float(err[m].abs().mean()), "bias": float(err[m].mean()),
                             "rank_corr": float(np.nanmean(rc[md.values]))}

    summ = []
    for (h, s), g in daily.groupby(["duration_h", "signal"]):
        pf = daily[(daily.duration_h == h) & (daily.signal == "actual")].set_index("day")
        g = g.set_index("day")
        for per in ["full", "H1", "H2"]:
            m = period_mask(pd.Series(g.index, index=g.index), per)
            gp, pp = g[m.values], pf.loc[g.index[m.values]]
            rec = {"duration_h": h, "signal": s, "period": per, "days": len(gp),
                   "realised_eur_per_mw": gp.realised_eur.sum() / BASE.power_mw,
                   "pf_eur_per_mw": pp.realised_eur.sum(),
                   "retained_pct": 100 * gp.realised_eur.sum() / pp.realised_eur.sum(),
                   "implied_eur_per_mw": gp.implied_eur.sum(),
                   "implied_over_pf": gp.implied_eur.sum() / pp.realised_eur.sum(),
                   "efc_per_day": gp.efc.mean(),
                   "eur_per_mw_day": gp.realised_eur.mean()}
            if s != "actual":
                rec.update(acc[(s, per)])
            summ.append(rec)
    summary = pd.DataFrame(summ)
    summary.to_csv(RES / "value_by_scenario.csv", index=False, float_format="%.4f")

    # paired moving-block bootstrap of daily realised differences (2 h)
    d2 = daily[daily.duration_h == 2.0].pivot(index="day", columns="signal", values="realised_eur")
    pairs = [("ens_nb", "stack_C3_exante"), ("ens_nb", "naive_d1"), ("stack_C3_exante", "naive_d1"),
             ("ens_nb", "ens"), ("stack_C3_exante", "stack_M0_exante"), ("ens_nb", "lear_nb")]
    boots = []
    for a, b in pairs:
        for per in ["full", "H1", "H2"]:
            m = period_mask(pd.Series(d2.index, index=d2.index), per).values
            mean, lo, hi = block_bootstrap_ci((d2[a] - d2[b]).to_numpy()[m], seed=6)
            boots.append({"a": a, "b": b, "period": per, "mean_eur_day": mean, "lo90": lo, "hi90": hi})
    pd.DataFrame(boots).to_csv(RES / "bootstrap_differences_2h.csv", index=False, float_format="%.3f")

    # retained value vs accuracy across the ex-ante models (descriptive, n=9)
    ex = summary[(summary.signal.isin(EXANTE)) & (summary.period == "full")]
    link = {}
    for h in DURATIONS:
        e = ex[ex.duration_h == h]
        link[f"{h:.0f}h"] = {
            "spearman_retained_vs_mae": float(e[["retained_pct", "mae"]].corr("spearman").iloc[0, 1]),
            "spearman_retained_vs_rankcorr": float(e[["retained_pct", "rank_corr"]].corr("spearman").iloc[0, 1]),
        }

    # sensitivities (2 h): wear cost and cycle cap
    sens = []
    for wear in [0.0, 5.0, 10.0, 20.0]:
        for cap in [1.0, 2.0, None]:
            bat = replace(with_duration(BASE, 2.0), wear_eur_mwh=wear, max_cycles_per_day=cap)
            pfv = run_days(panel, "actual", bat)
            for s in ["actual", "ens_nb", "stack_C3_exante", "naive_d1"]:
                r = pfv if s == "actual" else run_days(panel, s, bat)
                sens.append({"wear_eur_mwh": wear, "cycle_cap": "none" if cap is None else cap,
                             "signal": s, "realised_eur_per_mw": r.realised_eur.sum(),
                             "retained_pct": 100 * r.realised_eur.sum() / pfv.realised_eur.sum(),
                             "efc_per_day": r.efc.mean()})
            print(f"sens wear {wear} cap {cap} done", flush=True)
    pd.DataFrame(sens).to_csv(RES / "sensitivity_2h.csv", index=False, float_format="%.3f")

    # model-world valuation across regimes on native local days (2025 vs 2026 H1/H2), 2 h
    nat = load_native_2025_2026()
    bat2 = with_duration(BASE, 2.0)
    nat = nat.rename(columns={"da_price_eur_mwh": "actual_da"})
    regime_rows = []
    for s in ["actual_da", "M0_stack", "C3_rolling90_linear"]:
        r = run_days(nat, s, bat2, actual="actual_da")
        r["regime"] = np.where(r.day < pd.Timestamp("2026-01-01"), "2025",
                               np.where(r.day <= pd.Timestamp(H1[1]), "2026-H1", "2026-H2"))
        regime_rows.append(r)
    reg = pd.concat(regime_rows, ignore_index=True)
    reg.to_csv(RES / "model_world_daily_2025_2026.csv.gz", index=False, float_format="%.4f")
    regime = []
    pf_reg = reg[reg.signal == "actual_da"].set_index("day")
    nat["spread"] = 0.0
    sp = nat.groupby("day")["actual_da"].agg(lambda x: x.max() - x.min())
    for (s, rg), g in reg.groupby(["signal", "regime"]):
        g = g.set_index("day")
        pf = pf_reg.loc[g.index]
        regime.append({"signal": s, "regime": rg, "days": len(g),
                       "pf_actual_eur_per_mw_day": pf.realised_eur.mean(),
                       "implied_eur_per_mw_day": g.implied_eur.mean(),
                       "realised_eur_per_mw_day": g.realised_eur.mean(),
                       "implied_over_pf": g.implied_eur.sum() / pf.realised_eur.sum(),
                       "retained_pct": 100 * g.realised_eur.sum() / pf.realised_eur.sum(),
                       "actual_daily_spread_mean": float(sp.loc[g.index].mean())})
    regime = pd.DataFrame(regime)
    regime.to_csv(RES / "model_world_by_regime_2h.csv", index=False, float_format="%.4f")

    # concentration of PF value (2 h)
    pf2 = daily[(daily.duration_h == 2.0) & (daily.signal == "actual")]
    conc = {}
    for per in ["full", "H1", "H2"]:
        m = period_mask(pf2["day"], per)
        v = pf2.realised_eur[m].to_numpy()
        conc[per] = {"top10pct_days_share": top_share(v, 0.10), "negative_days": int((v < 0).sum()),
                     "mean_eur_day": float(v.mean())}

    out = {
        "battery_base": {"power_mw": BASE.power_mw, "rte": BASE.rte, "soc_start_frac": BASE.soc_start_frac,
                         "max_cycles_per_day": BASE.max_cycles_per_day, "fee_eur_mwh": BASE.fee_eur_mwh,
                         "wear_eur_mwh": BASE.wear_eur_mwh, "durations_h": DURATIONS},
        "test_days": int(panel.day.nunique()),
        "annualisation_factor": ANN,
        "value_by_scenario": summary.to_dict(orient="records"),
        "retained_vs_accuracy_spearman": link,
        "pf_value_concentration_2h": conc,
        "model_world_by_regime_2h": regime.to_dict(orient="records"),
        "bootstrap_2h": boots,
    }
    (RES / "summary.json").write_text(json.dumps(out, indent=2, default=float))
    print("done")


if __name__ == "__main__":
    main()
