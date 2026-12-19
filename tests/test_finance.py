import numpy as np
import pytest

from epmbess.finance import annuity_factor_faded, breakeven_capex_eur_per_kwh, plain_annuity


def test_plain_annuity_closed_form():
    r, n = 0.08, 15
    assert plain_annuity(r, n) == pytest.approx((1 - (1 + r) ** -n) / r)


def test_fade_lowers_factor_and_breakeven():
    assert annuity_factor_faded(0.08, 15, 0.03) < annuity_factor_faded(0.08, 15, 0.0)
    a = breakeven_capex_eur_per_kwh(100_000, 2, 0.08, 15, 0.0, 10)
    b = breakeven_capex_eur_per_kwh(100_000, 2, 0.08, 15, 0.03, 10)
    assert b < a


def test_npv_zero_at_breakeven():
    val, e, r, n, f, fom = 90_000.0, 2.0, 0.07, 12, 0.02, 8.0
    capex = breakeven_capex_eur_per_kwh(val, e, r, n, f, fom) * e * 1000
    y = np.arange(1, n + 1)
    npv = np.sum((val * (1 - f) ** (y - 1) - fom * 1000) / (1 + r) ** y) - capex
    assert abs(npv) < 1e-6


def test_invalid_life():
    with pytest.raises(ValueError):
        annuity_factor_faded(0.08, 0, 0.0)
