"""Figure 05: break-even capex by scenario and duration (base 8 %, 2 %/yr fade)."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
df = pd.read_csv(ROOT / "results" / "breakeven_capex.csv")
b = df[(df.rate == 0.08) & (df.fade == 0.02)]
sigs = ["actual", "ens_nb", "ols_drivers_rolling", "naive_d1", "stack_C3_exante", "stack_M0_exante"]
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
for k, (col, title) in enumerate([("breakeven_realised_eur_kwh", "Dispatched on scenario, settled at realised DA"),
                                  ("breakeven_implied_eur_kwh", "Valued inside the scenario price world")]):
    p = b[b.signal.isin(sigs)].pivot(index="signal", columns="duration_h", values=col).loc[sigs]
    p.plot.bar(ax=ax[k], width=0.8)
    ax[k].set_title(title, fontsize=10)
    ax[k].set_xlabel("")
    ax[k].legend(title="duration h", fontsize=8)
    ax[k].grid(axis="y", alpha=0.3)
ax[0].set_ylabel("break-even all-in capex, EUR/kWh")
fig.suptitle("DE-LU DA arbitrage only, 2026 Jan-Oct x365/304; ASSUMED 8 % WACC, 15 yr, 2 %/yr fade, 10 EUR/kW/yr FOM", fontsize=9)
fig.tight_layout()
fig.savefig(ROOT / "figures" / "05_breakeven_capex.png", dpi=130)
