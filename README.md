# epm-bess-value-from-scenarios

**Step 6 of the [European Power Market Lab](https://github.com/DataWithSyed/eu-power-market-lab).** How much day-ahead arbitrage value does a battery capture on DE-LU in 2026, and how much of it survives when the battery is dispatched on, or valued with, the lab's own price scenarios? The scenarios are the step-5 ex-ante forecasts (ML ensemble, LEAR, GBM, driver OLS, stack C3/M0, naive) and the step-2 merit-order "model worlds". The test runs 2026-01-01 → 2026-10-31 (304 days) with an H1 (Jan–May) / H2 (Jun–Oct) split.

> Related, not duplicated: [`de-day-ahead-price-forecasting`](https://github.com/DataWithSyed/de-day-ahead-price-forecasting) (BESS value of its own forecasts), [`de-bess-reserve-revenue-stacking`](https://github.com/DataWithSyed/de-bess-reserve-revenue-stacking) (DA + FCR/aFRR stacking) and [`gridpilot`](https://github.com/DataWithSyed/gridpilot) (paper-trading agent). This repo asks a lab-specific question: does the **fundamental view** of steps 2–4 lead to good battery decisions and valuations, and what does the step-5 accuracy ranking mean in euros?

## Problem

Steps 2–4 built a transparent merit-order stack that explains 2025 well but under-prices Jun–Oct 2026 by about 35 €/MWh. Step 5 showed that statistical forecasters beat the rolling stack by 37 % in MAE. For a battery the price **level** matters less than the **intraday shape**. So:

1. What share of perfect-foresight (PF) arbitrage value does each ex-ante scenario keep, in H1 and H2?
2. Does forecast MAE predict that share, or does the shape (rank order of hours)?
3. If an investor valued a battery inside the stack-model price world, how wrong would the valuation be, and does it change across 2025 / 2026-H1 / 2026-H2?

## Method

- **Battery** (register in [`docs/assumptions.md`](docs/assumptions.md)): 1 MW, 1/2/4 h, RTE 0.88 (ASSUMED), empty at midnight and back to empty at day end, 1 cycle/day cap (ASSUMED; sensitivity 2/none), **sourced** exchange fee 0.015 €/MWh (ECC Lux DA clearing, Price List 085b; lower bound), wear cost 5 €/MWh discharged (ASSUMED; sensitivity 0–20).
- **Daily LP** (`src/epmbess/lp.py`, scipy HiGHS): maximise Σ p·(d − c) − fee·(c + d) − wear·d subject to SoC dynamics, power/energy bounds, terminal SoC and the cycle cap.
- **Dispatch value** (`realised`): solve the LP on a scenario's 24 prices, then settle the schedule at the realised DA price. PF = LP on realised prices (the upper bound).
- **Valuation** (`implied`): the scenario's own LP optimum valued at the scenario's prices. This is what a planner who trusts that price world would *believe* the battery earns. Reported as implied / PF.
- **Scenarios**: 9 ex-ante step-5 forecasts plus the step-2 stack M0 / C3 prices on realised residual load (ORACLE worlds). For the 2025 vs 2026 comparison the step-2 M0 world is run on native local days (23/24/25 h).
- **Uncertainty**: paired moving-block bootstrap (7-day blocks, 2,000 draws, 90 % CI) on daily € differences.

## Key results (measured, `results/`)

Realised-price PF (net of fee and wear) over the 304-day test: **41,460 / 78,937 / 136,428 € per MW** for 1 / 2 / 4 h. For 2 h that is 212 €/MW/day in H1 and **306 in H2 (+44 %)**, tracking the mean daily max–min spread (131 → 185 €/MWh). Scaled ×365/304, 2 h PF ≈ 94.8 k€/MW/yr (labelled scaling, not a calendar year).

| Scenario (2 h, base case) | MAE €/MWh | daily rank corr. | % of PF full | H1 | H2 | implied / PF |
|---|---|---|---|---|---|---|
| **Ensemble + neighbours** | 14.25 | 0.956 | **98.0** | 97.8 | 98.2 | 0.955 |
| Ensemble | 15.10 | 0.952 | 97.8 | 97.4 | 98.1 | 0.946 |
| Driver OLS rolling | 23.63 | 0.937 | **97.7** | 96.7 | 98.4 | 0.649 |
| GBM + neighbours | 15.46 | 0.947 | 97.0 | 97.0 | 97.1 | 0.985 |
| LEAR + neighbours | 16.49 | 0.942 | 97.0 | 96.5 | 97.4 | 0.945 |
| Naive D-1 | 32.78 | 0.804 | 90.5 | 87.8 | 92.4 | 1.000 |
| Seasonal naive D-7 | 42.17 | 0.815 | 88.5 | 83.4 | 91.9 | 0.981 |
| **Stack C3 rolling (ex-ante)** | 22.67 | 0.915 | **86.9** | 82.8 | 89.7 | 0.661 |
| Stack M0 (ex-ante) | 30.42 | 0.915 | 83.6 | 81.0 | 85.4 | 0.594 |
| *Stack C3 world (ORACLE)* | 22.07 | 0.904 | 85.1 | 82.0 | 87.2 | 0.733 |
| *Stack M0 world (ORACLE)* | 27.06 | 0.904 | 81.0 | 79.0 | 82.3 | 0.715 |

![Value retained by scenario](figures/01_retained_value_by_scenario.png)

Findings:

1. **Good forecasts leave little on the table.** Dispatching on the step-5 best forecast keeps **98.0 %** of PF for 2 h (97.2 % at 1 h, 98.5 % at 4 h): 77,381 vs 78,937 €/MW. It beats naive D-1 by **+19.5 €/MW/day [14.0, 24.6]** and the rolling stack by **+29.0 [22.3, 37.9]**. Neighbour features add only +0.6 €/day [0.1, 1.3] over the plain ensemble, although they cut MAE by 0.85 €/MWh.
2. **The fundamental stack makes worse battery decisions than yesterday's prices. This is an honest negative result.** Stack C3 has a better MAE than naive D-1 (22.7 vs 32.8) but keeps less value: 86.9 % vs 90.5 %, a difference of **−9.5 €/MW/day [−19.9, −1.5]**. The stack's isolated-zone step function produces flat price blocks, and on some days no spread at all (0.91 vs 1.00 cycles/day). Even with realised residual load (ORACLE) the stack worlds keep only 81–85 %.
3. **MAE is the wrong yardstick for storage.** Driver OLS rolling has an MAE of 23.6, like C3, but keeps **97.7 %**, as much as the ML ensemble. Its hourly regression on residual load gets the rank order of hours right. Across the 9 ex-ante models, retained value ranks with daily rank correlation (Spearman 0.80) a little more closely than with MAE (−0.73). That is descriptive only, with n = 9.
4. **Stack price worlds undervalue the battery by 23–48 %.** Valued at its own prices, the M0 world implies **52 %** of realised PF value in 2025, 64 % in 2026-H1 and 77 % in 2026-H2 (C3 world: 62 % / 81 % in H1 / H2). The undervaluation is largest in 2025, the year the stack fits best on level (step 2). Spreads, not levels, drive storage value. A stack-based investment case would understate DA arbitrage. The ML forecasts imply 94–99 % (mild spread shrinkage), and naive D-1 ≈ 100 % (same distribution, shifted a day).
5. **Spreads widened in H2 and every scenario kept more of them.** Ex-ante retention rises from H1 to H2 for every model. The stack's H2 level bias (−38 €/MWh for M0) is mostly irrelevant to dispatch, while the shape errors that matter shrink when spreads are wide.
6. **Sensitivities (2 h).** Lifting the cycle cap to 2/day raises PF from 78.9 k to 87.9 k€/MW (+11 %, 1.58 cycles/day used at 5 €/MWh wear). The ranking ensemble > naive > stack C3 holds in all 12 wear × cap cases. Ensemble retention stays at 97.1–98.1 %; C3 falls to 80.9 % with no cap at 20 €/MWh wear.

![Retained value vs MAE](figures/02_retained_vs_mae.png)
![Stack-world valuation](figures/03_model_world_valuation.png)
![Cumulative value](figures/04_cumulative_value_2h.png)

## v0.2.0: break-even capex layer (DA arbitrage only)

`scripts/run_breakeven_capex.py` (module `src/epmbess/finance.py`) converts the measured full-window value (×365/304) into the **all-in capex per kWh of usable energy at which NPV = 0**. No capex number is assumed, so the question is: what would a battery have to cost for DA arbitrage alone to pay for itself? All financial inputs are **ASSUMED** (A13–A16): real WACC 6/8/10 %, 15-year life, usable-capacity fade 0/2/3 %/yr with revenue scaling with capacity and no augmentation, fixed O&M 10 €/kW/yr. No LP re-run is needed. Outputs: `results/breakeven_capex.csv` and `breakeven_capex_summary.json`.

Base case (8 %, 2 %/yr fade), €/kWh:

| Signal | 1 h | 2 h | 4 h | 2 h valued inside own price world |
|---|---|---|---|---|
| Perfect foresight | 296 | **321** | 293 | 321 |
| Ensemble + neighbours | 286 | 314 | 288 | 304 |
| Driver OLS rolling | 285 | 313 | 287 | 193 |
| Naive D-1 | 258 | 286 | 266 | 321 |
| Stack C3 (ex-ante) | 236 | 273 | 259 | 197 |
| Stack M0 (ex-ante) | 209 | 261 | 262 | **173** |

- Across the 9 WACC × fade cases the 2 h PF break-even ranges from **271 to 412 €/kWh**.
- **2 h has the highest break-even per kWh** in every case. Going to 4 h adds 73 % more €/MW (163.8 k vs 94.8 k€/MW/yr) but needs twice the energy, so 4 h is lower per kWh (293 vs 321 in the base case). For 1 h, the first-hour spread is worth more per kWh, but there is too little of it.
- Dispatching on the stack C3 instead of the ensemble costs **41 €/kWh** of break-even capex at 2 h (273 vs 314).
- A planner who **valued** the battery inside the stack M0 price world would accept capex of only 173 €/kWh, 46 % below the 321 a PF settlement supports. Driver OLS dispatches as well as the ML models (313), but its own price world implies just 193.
- These numbers are break-even thresholds, not a feasibility verdict: no capex benchmark is compared. Revenues are DA-only, from one 10-month window, assumed flat in real terms for 15 years, and price-taking. Cannibalisation and the Nov–Dec months are ignored, and reserve or intraday revenue is excluded.

![Break-even capex](figures/05_breakeven_capex.png)

## How to run

```bash
pip install -r requirements.txt
python -m pytest -q                 # 15 tests
python scripts/run_bess_value.py    # ~1 min single core, < 300 MB RAM; writes results/
python scripts/make_figures.py      # figures/
python scripts/run_breakeven_capex.py && python scripts/make_breakeven_figure.py   # v0.2.0 layer
```

Outputs: `results/value_by_scenario.csv` (all scenarios × durations × periods), `daily_values.csv.gz`, `bootstrap_differences_2h.csv`, `sensitivity_2h.csv`, `model_world_by_regime_2h.csv`, `model_world_daily_2025_2026.csv.gz` and `summary.json`.

## Assumptions

See [`docs/assumptions.md`](docs/assumptions.md). The most influential ones are the ASSUMED RTE 0.88, the 1 cycle/day cap, the 5 €/MWh wear cost and the empty-at-midnight convention. The only sourced cost is the ECC clearing fee, which is a lower bound because the EPEX trading fee is not public.

## Limitations

- Day-ahead arbitrage only, hourly. No 15-min shape, intraday, FCR/aFRR or imbalance (see `de-bess-reserve-revenue-stacking` for stacking). Price taker, no grid fees.
- The test window is 10 months of 2026 with one regime split. The scaling ×365/304 ignores Nov–Dec.
- Point forecasts only. The step-5 forecasts were produced once, so there is no re-estimation uncertainty.
- The bootstrap does not correct for multiple comparisons. The rank-correlation vs MAE comparison uses only 9 models.
- The stack worlds inherit every step-2 ASSUMPTION (efficiency bands, isolated zone). Their poor spread shape is a property of that model, not of fundamental modelling in general.

## Data and licences

- DE-LU day-ahead price: Bundesnetzagentur | SMARD.de via Energy-Charts.info, CC BY 4.0. Residual load: Energy-Charts (Fraunhofer ISE), CC BY 4.0.
- Step-5 forecasts and step-2 stack prices are derived data from the lab repos (MIT code, data under the source licences). Provenance is in [`data/processed/README.md`](data/processed/README.md).

## References (DOIs checked on Crossref, 2026-11-16)

- Lago, Marcjasz, De Schutter & Weron (2021). Forecasting day-ahead electricity prices: a review of state-of-the-art algorithms, best practices and an open-access benchmark. *Applied Energy* 293. [10.1016/j.apenergy.2021.116983](https://doi.org/10.1016/j.apenergy.2021.116983)
- Künsch (1989). The jackknife and the bootstrap for general stationary observations. *Annals of Statistics* 17(3). [10.1214/aos/1176347265](https://doi.org/10.1214/aos/1176347265)

## Series

Part of the [European Power Market Lab](https://github.com/DataWithSyed/eu-power-market-lab). Previous step: [`epm-price-forecast-benchmark`](https://github.com/DataWithSyed/epm-price-forecast-benchmark). Next and final step: the [lab report and dashboard](https://github.com/DataWithSyed/eu-power-market-lab/blob/main/report/README.md) in the umbrella `report/` (series complete).

MIT licence (code). Data keep their own licences.
