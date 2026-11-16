# Processed data (provenance)

| File | Source | Notes |
|---|---|---|
| `step5_forecasts_test.csv.gz` | `results/forecasts_test.csv.gz` of [`epm-price-forecast-benchmark`](https://github.com/DataWithSyed/epm-price-forecast-benchmark) at commit 09c482a (byte-identical) | 304 days × 24 h (2026-01-01 → 2026-10-31), DST-normalised (spring hour interpolated, autumn hour averaged). `actual` = realised DE-LU day-ahead price (Bundesnetzagentur / SMARD.de via Energy-Charts, CC BY 4.0). Ex-ante forecast columns use the D-1 12:00 information set; `*_oracle*` columns are ORACLE references |
| `step2_model_prices.csv.gz` | `M0_stack` / `C3_rolling90_linear` from [`epm-merit-order-model`](https://github.com/DataWithSyed/epm-merit-order-model), shipped unchanged by step 5 | Stack prices on *realised* residual load (ORACLE "model worlds"), UTC timestamps, 2025-01 → 2026-10 |
| `da_price_rl_hourly.csv.gz` | `timestamp`, `da_price_eur_mwh`, `residual_load_mw` columns of the step-2 `hourly_panel.csv` (values unchanged) | Energy-Charts / SMARD, CC BY 4.0, 16,056 h UTC |
