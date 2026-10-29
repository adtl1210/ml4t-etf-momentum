from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from etfmom.features import FEATURES, compute_features

PANEL = Path(__file__).resolve().parents[1] / "data" / "processed" / "panel.parquet"
SYMBOLS = ["SPY", "QQQ", "IEF", "TLT", "GLD"]


def synthetic_panel(n_days: int = 700, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2010-01-01", periods=n_days)
    rows = []
    for s in SYMBOLS:
        ret = rng.normal(0.0003, 0.01, n_days)
        ret[0] = np.nan
        rows.append(pd.DataFrame({"date": dates, "symbol": s, "ret_cc": ret}))
    return pd.concat(rows, ignore_index=True)


def assert_same_up_to(full: pd.DataFrame, short: pd.DataFrame, cutoff: pd.Timestamp) -> None:
    a = full[full["date"] <= cutoff].reset_index(drop=True)
    b = short[short["date"] <= cutoff].reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b, check_exact=False, rtol=1e-12, atol=1e-12)


def test_truncation_synthetic():
    """Deleting every row after a cutoff must not change any feature on or before the cutoff."""
    panel = synthetic_panel()
    cutoff = panel["date"].sort_values().unique()[500]
    full = compute_features(panel)
    short = compute_features(panel[panel["date"] <= cutoff])
    assert_same_up_to(full, short, cutoff)


def test_future_shock_does_not_move_past():
    """A huge return shock after the cutoff must leave earlier features untouched."""
    panel = synthetic_panel()
    cutoff = panel["date"].sort_values().unique()[400]
    shocked = panel.copy()
    shocked.loc[shocked["date"] > cutoff, "ret_cc"] += 0.5
    assert_same_up_to(compute_features(panel), compute_features(shocked), cutoff)


def test_mom_252_skip21_matches_hand_formula():
    panel = synthetic_panel()
    feats = compute_features(panel)
    spy = panel[panel["symbol"] == "SPY"].set_index("date")["ret_cc"]
    t = spy.index[600]
    window = spy.iloc[600 - 251:600 - 20]  # returns from t-251 .. t-21 compound to tri[t-21]/tri[t-252]
    expected = (1 + window).prod() - 1
    got = feats.set_index(["date", "symbol"]).loc[(t, "SPY"), "mom_252_skip21"]
    assert got == pytest.approx(expected, rel=1e-12)


def test_warmup_is_nan_and_columns_complete():
    feats = compute_features(synthetic_panel())
    assert list(feats.columns) == ["date", "symbol", *FEATURES]
    first_dates = feats["date"].sort_values().unique()[:251]
    assert feats.loc[feats["date"].isin(first_dates), "mom_252_skip21"].isna().all()


@pytest.mark.skipif(not PANEL.exists(), reason="run scripts/build_dataset.py first")
def test_truncation_real_panel():
    """Same truncation test on the real development panel, cut at 2015-12-31."""
    panel = pd.read_parquet(PANEL)
    cutoff = pd.Timestamp("2015-12-31")
    assert_same_up_to(compute_features(panel), compute_features(panel[panel["date"] <= cutoff]), cutoff)
