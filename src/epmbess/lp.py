"""Daily battery arbitrage LP (price-taker, day-ahead, paper model).

Decision variables per hour t: charge c_t, discharge d_t (MW at the grid side), state of
charge s_t (MWh). Objective: max sum_t p_t (d_t - c_t) - fee (c_t + d_t) - wear * d_t.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix


@dataclass(frozen=True)
class Battery:
    power_mw: float = 1.0
    energy_mwh: float = 2.0
    rte: float = 0.88            # ASSUMED round-trip efficiency (split sqrt each way)
    soc_start_frac: float = 0.0  # ASSUMED: empty at midnight, back to the same SoC at day end
    max_cycles_per_day: float | None = 1.0  # ASSUMED warranty-style cap on discharged energy
    fee_eur_mwh: float = 0.015   # SOURCED: ECC Lux DA clearing, Price List 085b (2 Nov 2026)
    wear_eur_mwh: float = 5.0    # ASSUMED degradation cost per MWh discharged

    @property
    def eta(self) -> float:
        return float(np.sqrt(self.rte))


def solve_day(prices: np.ndarray, bat: Battery) -> tuple[np.ndarray, np.ndarray]:
    """Return (charge, discharge) MW arrays that maximise the objective on `prices`."""
    p = np.asarray(prices, dtype=float)
    T = len(p)
    if T == 0:
        return np.zeros(0), np.zeros(0)
    if not np.all(np.isfinite(p)):
        raise ValueError("prices contain NaN/inf")
    eta = bat.eta
    # x = [c(0..T-1), d(0..T-1), s(0..T-1)]
    cost = np.concatenate([p + bat.fee_eur_mwh, -p + bat.fee_eur_mwh + bat.wear_eur_mwh, np.zeros(T)])
    rows, cols, vals = [], [], []
    for t in range(T):
        rows += [t, t, t]
        cols += [2 * T + t, t, T + t]
        vals += [1.0, -eta, 1.0 / eta]
        if t > 0:
            rows.append(t)
            cols.append(2 * T + t - 1)
            vals.append(-1.0)
    s0 = bat.soc_start_frac * bat.energy_mwh
    b_eq = np.zeros(T)
    b_eq[0] = s0
    # terminal SoC = start SoC
    rows.append(T)
    cols.append(3 * T - 1)
    vals.append(1.0)
    b_eq = np.append(b_eq, s0)
    A_eq = coo_matrix((vals, (rows, cols)), shape=(T + 1, 3 * T)).tocsr()
    A_ub = b_ub = None
    if bat.max_cycles_per_day is not None:
        row = np.zeros(3 * T)
        row[T:2 * T] = 1.0 / eta  # energy leaving the cells
        A_ub = row[None, :]
        b_ub = [bat.max_cycles_per_day * bat.energy_mwh * T / 24.0]
    bounds = [(0, bat.power_mw)] * (2 * T) + [(0, bat.energy_mwh)] * T
    res = linprog(cost, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="highs")
    if res.status != 0:
        raise RuntimeError(f"LP failed: {res.message}")
    x = res.x
    c, d = x[:T], x[T:2 * T]
    c[c < 1e-9] = 0.0
    d[d < 1e-9] = 0.0
    return c, d


def settle(c: np.ndarray, d: np.ndarray, prices: np.ndarray, bat: Battery) -> float:
    """Net cash (EUR) of a schedule settled at `prices` incl. fee and wear cost."""
    p = np.asarray(prices, dtype=float)
    return float(np.sum(p * (d - c)) - bat.fee_eur_mwh * np.sum(c + d) - bat.wear_eur_mwh * np.sum(d))


def discharged_cell_mwh(d: np.ndarray, bat: Battery) -> float:
    return float(np.sum(d) / bat.eta)
