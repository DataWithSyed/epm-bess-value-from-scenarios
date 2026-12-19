"""Investment layer: break-even capex from measured day-ahead arbitrage value.

No capex figure is assumed. Instead the measured annualised DA value is turned into the
maximum all-in capex (EUR per kWh of usable energy) at which the project's NPV is zero,
under ASSUMED discount rate, life, capacity fade and fixed O&M. This answers "what would a
battery have to cost for DA arbitrage alone to pay for it?" per scenario and duration.
"""
from __future__ import annotations

import numpy as np


def annuity_factor_faded(rate: float, life_yr: int, fade_per_yr: float) -> float:
    """Sum over years 1..life of (1 - fade)^(y-1) / (1 + rate)^y.

    Revenue is assumed to scale with usable capacity, which fades geometrically
    (ASSUMED; no augmentation). fade=0 gives the ordinary annuity factor.
    """
    if life_yr <= 0:
        raise ValueError("life_yr must be positive")
    y = np.arange(1, life_yr + 1)
    return float(np.sum((1.0 - fade_per_yr) ** (y - 1) / (1.0 + rate) ** y))


def plain_annuity(rate: float, life_yr: int) -> float:
    return annuity_factor_faded(rate, life_yr, 0.0)


def breakeven_capex_eur_per_kwh(annual_value_eur_per_mw: float, energy_mwh_per_mw: float,
                                rate: float, life_yr: int, fade_per_yr: float,
                                fom_eur_per_kw_yr: float) -> float:
    """Capex (EUR/kWh usable) at which NPV = 0.

    NPV = annual_value * AF_faded - FOM * AF_plain - capex. Fixed O&M (EUR/kW/yr, ASSUMED)
    is not faded. Result can be negative when FOM exceeds the value.
    """
    af_f = annuity_factor_faded(rate, life_yr, fade_per_yr)
    af_p = plain_annuity(rate, life_yr)
    npv_per_mw = annual_value_eur_per_mw * af_f - fom_eur_per_kw_yr * 1000.0 * af_p
    return npv_per_mw / (energy_mwh_per_mw * 1000.0)
