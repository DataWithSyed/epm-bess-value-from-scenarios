import numpy as np
import pandas as pd
import pytest

from epmbess.evaluate import block_bootstrap_ci, daily_rank_corr, run_days, top_share, with_duration
from epmbess.lp import Battery, settle, solve_day
from epmbess.scenarios import load_native_2025_2026, load_test_panel

LOSSLESS = Battery(rte=1.0, fee_eur_mwh=0.0, wear_eur_mwh=0.0, max_cycles_per_day=None)


def test_lossless_two_price_day_matches_hand_value():
    p = np.array([10.0] * 12 + [110.0] * 12)
    c, d = solve_day(p, LOSSLESS)
    assert settle(c, d, p, LOSSLESS) == pytest.approx(200.0)  # 2 MWh x 100 spread


def test_soc_bounds_power_and_terminal_soc():
    rng = np.random.default_rng(1)
    bat = Battery()
    p = rng.normal(100, 40, 24)
    c, d = solve_day(p, bat)
    assert c.max() <= bat.power_mw + 1e-9 and d.max() <= bat.power_mw + 1e-9
    soc = np.cumsum(bat.eta * c - d / bat.eta)
    assert soc.min() >= -1e-7 and soc.max() <= bat.energy_mwh + 1e-7
    assert soc[-1] == pytest.approx(0.0, abs=1e-7)


def test_cycle_cap_binds():
    p = np.tile([0.0, 200.0], 12)
    bat = Battery(max_cycles_per_day=1.0, wear_eur_mwh=0.0)
    c, d = solve_day(p, bat)
    assert d.sum() / bat.eta <= bat.energy_mwh + 1e-7


def test_flat_prices_do_not_trade_with_costs():
    c, d = solve_day(np.full(24, 80.0), Battery())
    assert c.sum() == 0 and d.sum() == 0


def test_perfect_foresight_is_upper_bound_on_real_panel():
    panel = load_test_panel()
    sub = panel[panel.day < "2026-01-15"]
    bat = with_duration(Battery(), 2.0)
    pf = run_days(sub, "actual", bat)
    for s in ["ens_nb", "naive_d1", "stack_C3_exante"]:
        r = run_days(sub, s, bat)
        assert (r.realised_eur.to_numpy() <= pf.realised_eur.to_numpy() + 1e-6).all()


def test_implied_equals_realised_for_actual_signal():
    panel = load_test_panel()
    sub = panel[panel.day < "2026-01-08"]
    r = run_days(sub, "actual", Battery())
    assert np.allclose(r.realised_eur, r.implied_eur)


def test_test_panel_shape_and_no_nan_signals():
    panel = load_test_panel()
    assert panel.day.nunique() == 304
    assert len(panel) == 304 * 24
    assert panel[["actual", "ens_nb", "stack_C3_exante", "naive_d1"]].notna().all().all()


def test_native_days_have_23_24_25_hours():
    nat = load_native_2025_2026()
    sizes = set(nat.groupby("day").size().unique())
    assert sizes <= {23, 24, 25} and 24 in sizes


def test_bootstrap_ci_contains_mean_and_is_ordered():
    x = np.random.default_rng(0).normal(5, 2, 300)
    m, lo, hi = block_bootstrap_ci(x, n_boot=500)
    assert lo < m < hi


def test_top_share_and_rank_corr():
    assert top_share(np.array([10.0] + [1.0] * 9), 0.1) == pytest.approx(10 / 19)
    df = pd.DataFrame({"day": ["a"] * 4, "actual": [1, 2, 3, 4], "f": [2, 4, 6, 8]})
    assert daily_rank_corr(df, "f").iloc[0] == pytest.approx(1.0)


def test_longer_duration_earns_more_under_pf():
    panel = load_test_panel()
    sub = panel[panel.day < "2026-02-01"]
    v = [run_days(sub, "actual", with_duration(Battery(), h)).realised_eur.sum() for h in (1, 2, 4)]
    assert v[0] < v[1] < v[2]
