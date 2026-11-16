"""Daily backtest: dispatch on a price scenario, settle at realised DA, summarise."""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from .lp import Battery, discharged_cell_mwh, settle, solve_day


def run_days(df: pd.DataFrame, signal: str, bat: Battery, actual: str = "actual",
             day_col: str = "day") -> pd.DataFrame:
    """For each day: LP on `signal`, settle at `actual`.

    Returns realised cash, implied cash (the signal's own optimum valued at the signal,
    i.e. what a planner using that scenario would *believe* the BESS earns) and cycles.
    """
    out = []
    for day, g in df.groupby(day_col, sort=True):
        sig = g[signal].to_numpy(float)
        act = g[actual].to_numpy(float)
        if not (np.all(np.isfinite(sig)) and np.all(np.isfinite(act))):
            continue
        c, d = solve_day(sig, bat)
        out.append({
            "day": day,
            "signal": signal,
            "realised_eur": settle(c, d, act, bat),
            "implied_eur": settle(c, d, sig, bat),
            "efc": discharged_cell_mwh(d, bat) / bat.energy_mwh,
            "hours": len(g),
        })
    return pd.DataFrame(out)


def daily_rank_corr(df: pd.DataFrame, signal: str, actual: str = "actual") -> pd.Series:
    """Spearman rank correlation of the 24 hourly values, per day (NaN on flat signals)."""
    def f(g):
        s = g[signal].to_numpy(float)
        a = g[actual].to_numpy(float)
        if np.ptp(s) == 0 or np.ptp(a) == 0:
            return np.nan
        return spearmanr(s, a).statistic
    return df.groupby("day").apply(f, include_groups=False)


def block_bootstrap_ci(x: np.ndarray, block: int = 7, n_boot: int = 2000, alpha: float = 0.10,
                       seed: int = 0) -> tuple[float, float, float]:
    """Moving-block bootstrap of the mean of a daily series. Returns (mean, lo, hi)."""
    x = np.asarray(x, float)
    n = len(x)
    rng = np.random.default_rng(seed)
    n_blocks = int(np.ceil(n / block))
    starts_max = n - block + 1
    means = np.empty(n_boot)
    for b in range(n_boot):
        st = rng.integers(0, starts_max, size=n_blocks)
        idx = (st[:, None] + np.arange(block)[None, :]).ravel()[:n]
        means[b] = x[idx].mean()
    lo, hi = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return float(x.mean()), float(lo), float(hi)


def top_share(values: np.ndarray, frac: float = 0.10) -> float:
    """Share of the total contributed by the top `frac` of observations."""
    v = np.sort(np.asarray(values, float))[::-1]
    k = max(1, int(round(frac * len(v))))
    tot = v.sum()
    return float(v[:k].sum() / tot) if tot != 0 else float("nan")


def with_duration(bat: Battery, hours: float) -> Battery:
    return replace(bat, energy_mwh=bat.power_mw * hours)
