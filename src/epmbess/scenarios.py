"""Load the lab price scenarios (step-5 forecasts, step-2 stack worlds, realised DA)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed"

# Ex-ante forecasts from step 5 (D-1 12:00 information set) used as dispatch signals.
EXANTE = {
    "ens_nb": "Ensemble + neighbours (step-5 best)",
    "ens": "Ensemble LEAR+GBM",
    "gbm_nb": "GBM + neighbours",
    "lear_nb": "LEAR + neighbours",
    "ols_drivers_rolling": "Driver OLS rolling",
    "stack_C3_exante": "Stack C3 rolling (ex-ante)",
    "stack_M0_exante": "Stack M0 (ex-ante)",
    "naive_d1": "Naive D-1",
    "naive_w1": "Seasonal naive D-7",
}
# Step-2 stack prices on realised residual load: ORACLE "model worlds".
MODEL_WORLDS = {
    "stack_M0_oracle_step2": "Stack M0 world (step 2, ORACLE)",
    "stack_C3_oracle_step2": "Stack C3 world (step 2, ORACLE)",
}
H1 = ("2026-01-01", "2026-05-31")
H2 = ("2026-06-01", "2026-10-31")


def load_test_panel(path: Path | None = None) -> pd.DataFrame:
    """304 days x 24 h DST-normalised test panel (2026-01-01..10-31) from step 5."""
    df = pd.read_csv(path or DATA / "step5_forecasts_test.csv.gz", parse_dates=["day"])
    df = df.sort_values(["day", "hour_local"]).reset_index(drop=True)
    counts = df.groupby("day").size()
    if not (counts == 24).all():
        raise ValueError("expected 24 hours per day in the step-5 panel")
    return df


def period_of(day: pd.Timestamp) -> str:
    return "H1" if day <= pd.Timestamp(H1[1]) else "H2"


def load_native_2025_2026() -> pd.DataFrame:
    """Realised DA + step-2 stack prices on native local days (23/24/25 h), 2025-01..2026-10."""
    a = pd.read_csv(DATA / "da_price_rl_hourly.csv.gz")
    m = pd.read_csv(DATA / "step2_model_prices.csv.gz")
    a["ts"] = pd.to_datetime(a["timestamp"], utc=True)
    m["ts"] = pd.to_datetime(m["timestamp"], utc=True)
    df = a.drop(columns="timestamp").merge(m.drop(columns="timestamp"), on="ts", how="inner")
    df["local"] = df["ts"].dt.tz_convert("Europe/Berlin")
    df["day"] = df["local"].dt.tz_localize(None).dt.normalize()
    df = df[(df["day"] >= "2025-01-01") & (df["day"] <= "2026-10-31")]
    return df.sort_values("ts").reset_index(drop=True)
