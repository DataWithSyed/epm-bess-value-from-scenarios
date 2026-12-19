# Assumptions register — epm-bess-value-from-scenarios

| ID | Item | Value | Status | Source / note |
|---|---|---|---|---|
| A1 | Battery power | 1 MW (results per MW) | Modelling choice | – |
| A2 | Durations | 1 h, 2 h, 4 h | Modelling choice | Base case 2 h |
| A3 | Round-trip efficiency | 0.88 (√ each way) | **ASSUMED** | Typical Li-ion AC-AC order of magnitude; not a vendor figure |
| A4 | Start / end SoC | empty at local midnight, back to empty at day end | **ASSUMED** | Isolates each day; no inter-day carry (gridpilot v0.6.0 found inter-day water value added nothing on DE-LU 2025-26) |
| A5 | Cycle cap | 1 equivalent full cycle of cell energy per day (sensitivity 2 / none) | **ASSUMED** | Warranty-style cap; no specific warranty |
| A6 | Exchange fee | 0.015 €/MWh on charge + discharge | **SOURCED** (lower bound) | ECC Lux DA clearing, ECC Price List 085b (2 Nov 2026) §4.1, retrieved 2026-11-10 for gridpilot `docs/fees.md`. EPEX trading fee not public → omitted |
| A7 | Degradation (wear) cost | 5 €/MWh discharged (sensitivity 0 / 10 / 20) | **ASSUMED** | Same convention as gridpilot; no public €/MWh wear tariff |
| A8 | Price taker | schedule does not move the price | **ASSUMED** | 1 MW is small vs DE-LU volume |
| A9 | Market | DE-LU day-ahead only, hourly means of the 15-min MTU | Scope | No intraday, reserves, imbalance or grid fees (EnWG §118(6) exemption ASSUMED) |
| A10 | Information set | ex-ante forecasts from step 5 (D-1 12:00); ORACLE stack worlds use realised residual load | Inherited | See step-5 `docs/assumptions.md` |
| A11 | Annualisation | ×365/304 where a per-year figure is quoted | Labelled scaling | The test window is 10 months (Jan–Oct 2026), not a calendar year; Nov–Dec seasonality is missing |
| A12 | LP artefacts | simultaneous charge/discharge is not excluded | Known | Standard LP relaxation; with RTE < 1 and positive costs it only occurs at negative prices and is rare |
| A13 | Discount rate | real WACC 8 % (grid 6 / 8 / 10 %) | **ASSUMED** | Round-number grid, not sourced; v0.2.0 break-even layer only |
| A14 | Economic life | 15 years, no residual value | **ASSUMED** | Order of magnitude for Li-ion BESS; not a vendor figure |
| A15 | Capacity fade | 2 %/yr geometric (grid 0 / 2 / 3 %), revenue ∝ usable capacity, no augmentation | **ASSUMED** | Proxy; augmentation capex not modelled |
| A16 | Fixed O&M | 10 €/kW/yr, not faded | **ASSUMED** | Round number; no source |
| A17 | Revenue path | measured 2026 Jan–Oct DA value ×365/304 held flat in real terms | **ASSUMED** | Ignores cannibalisation and spread trend |
