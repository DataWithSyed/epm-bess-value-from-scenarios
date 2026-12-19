# Changelog

## v0.2.0 (2026-12-19)
- Added the break-even capex layer: `src/epmbess/finance.py`, `scripts/run_breakeven_capex.py` and `scripts/make_breakeven_figure.py`. It reports the NPV = 0 capex in €/kWh by scenario × duration over a WACC × fade grid, for both dispatch value and in-world valuation.
- Outputs: `results/breakeven_capex.csv`, `results/breakeven_capex_summary.json` and `figures/05_breakeven_capex.png`.
- Base case (8 %, 15 yr, 2 %/yr fade, 10 €/kW/yr FOM, all ASSUMED): 2 h PF 321 €/kWh, ensemble 314, stack C3 273. The stack M0 world implies 173.
- Assumptions A13–A17 and 4 new tests (15 in total).

## v0.1.0 (2026-11-16)
- Initial release: EPM step 6 BESS arbitrage value under the lab's price scenarios.
