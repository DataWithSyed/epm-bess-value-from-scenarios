"""Figures for EPM step 6 from results/ (run scripts/run_bess_value.py first)."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES, FIG = ROOT / "results", ROOT / "figures"
FIG.mkdir(exist_ok=True)
LABEL = {
    "ens_nb": "Ensemble+nb", "ens": "Ensemble", "gbm_nb": "GBM+nb", "lear_nb": "LEAR+nb",
    "ols_drivers_rolling": "Driver OLS roll.", "stack_C3_exante": "Stack C3 ex-ante",
    "stack_M0_exante": "Stack M0 ex-ante", "naive_d1": "Naive D-1", "naive_w1": "Naive D-7",
    "stack_C3_oracle_step2": "C3 world (ORACLE)", "stack_M0_oracle_step2": "M0 world (ORACLE)",
}


def main() -> None:
    s = pd.read_csv(RES / "value_by_scenario.csv")
    s = s[s.signal != "actual"]
    # 1. retained value by scenario, 2 h, H1 vs H2
    d = s[s.duration_h == 2.0].pivot(index="signal", columns="period", values="retained_pct")
    d = d.sort_values("full")
    fig, ax = plt.subplots(figsize=(8, 5))
    y = range(len(d))
    ax.barh([i - 0.2 for i in y], d["H1"], height=0.4, label="H1 (Jan–May 2026)")
    ax.barh([i + 0.2 for i in y], d["H2"], height=0.4, label="H2 (Jun–Oct 2026)")
    ax.set_yticks(list(y), [LABEL[k] for k in d.index])
    ax.set_xlim(60, 100)
    ax.set_xlabel("Realised value as % of perfect foresight (1 MW / 2 MWh)")
    ax.set_title("BESS arbitrage value retained when dispatching on each price scenario")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(FIG / "01_retained_value_by_scenario.png", dpi=130)
    plt.close(fig)

    # 2. retained vs MAE
    e = s[(s.period == "full") & (s.duration_h == 2.0)]
    fig, ax = plt.subplots(figsize=(7, 5))
    sc = ax.scatter(e["mae"], e["retained_pct"], c=e["rank_corr"], cmap="viridis", s=70)
    for _, r in e.iterrows():
        off = (4, -10) if r.signal == "lear_nb" else (4, 3)
        ax.annotate(LABEL[r.signal], (r.mae, r.retained_pct), fontsize=8, xytext=off,
                    textcoords="offset points")
    ax.set_xlim(right=e["mae"].max() + 6)
    fig.colorbar(sc, label="mean daily Spearman rank corr.")
    ax.set_xlabel("Forecast MAE, €/MWh (test 2026-01..10)")
    ax.set_ylabel("% of perfect-foresight value (2 h)")
    ax.set_title("Value follows the intraday shape, not the price level")
    fig.tight_layout()
    fig.savefig(FIG / "02_retained_vs_mae.png", dpi=130)
    plt.close(fig)

    # 3. model-world valuation by regime
    r = pd.read_csv(RES / "model_world_by_regime_2h.csv")
    r = r[r.signal != "actual_da"]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    regimes = ["2025", "2026-H1", "2026-H2"]
    for k, (sig, lab) in enumerate([("M0_stack", "Stack M0 world"), ("C3_rolling90_linear", "Stack C3 world")]):
        rr = r[r.signal == sig].set_index("regime").reindex(regimes)
        ax.bar([i + (k - 0.5) * 0.38 for i in range(3)], 100 * rr["implied_over_pf"], width=0.38, label=lab)
    ax.axhline(100, color="k", lw=0.8)
    ax.set_xticks(range(3), regimes)
    ax.set_ylabel("Implied BESS value / realised-price PF value, %")
    ax.set_title("Stack-model price worlds undervalue 2 h arbitrage")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "03_model_world_valuation.png", dpi=130)
    plt.close(fig)

    # 4. cumulative realised value
    dd = pd.read_csv(RES / "daily_values.csv.gz", parse_dates=["day"])
    dd = dd[dd.duration_h == 2.0]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for sig in ["actual", "ens_nb", "ols_drivers_rolling", "naive_d1", "stack_C3_exante", "stack_M0_exante"]:
        g = dd[dd.signal == sig].sort_values("day")
        ax.plot(g.day, g.realised_eur.cumsum() / 1000, label="Perfect foresight" if sig == "actual" else LABEL[sig])
    ax.set_ylabel("Cumulative net cash, k€ per MW (2 h)")
    ax.set_title("DE-LU 2026 day-ahead arbitrage, paper backtest")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "04_cumulative_value_2h.png", dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    main()
