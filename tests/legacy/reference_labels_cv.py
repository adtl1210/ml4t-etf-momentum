from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from etfmom.cv import load_folds, split
from etfmom.labels import compute_labels

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "data" / "processed" / "panel.parquet"
SYMBOLS = ["SPY", "QQQ", "IEF", "TLT", "GLD"]


def synthetic_panel(n_days: int = 80, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2015-01-01", periods=n_days)
    rows = []
    for s in SYMBOLS:
        opens = 100 * np.cumprod(1 + rng.normal(0, 0.01, n_days))
        div = np.zeros(n_days)
        div[30] = 1.0  # one dividend with ex-date at session 30
        ret_oo = (opens + div) / np.roll(opens, 1) - 1
        ret_oo[0] = np.nan
        rows.append(pd.DataFrame({"date": dates, "symbol": s, "open": opens, "dividend": div,
                                  "ret_oo": ret_oo, "cash_rate": 0.0252}))
    return pd.concat(rows, ignore_index=True)


def test_label_uses_open_t1_to_open_t22_with_dividends():
    panel = synthetic_panel()
    labels = compute_labels(panel).set_index(["date", "symbol"])
    spy = panel[panel.symbol == "SPY"].reset_index(drop=True)
    t = 20  # window 21..42 contains the ex-date at 30
    gross = np.prod(1 + spy.ret_oo.iloc[t + 2:t + 23]) - 1
    expected = gross - 0.0252 * 21 / 252
    got = labels.loc[(spy.date[t], "SPY"), "fwd_ret_21"]
    assert got == pytest.approx(expected, rel=1e-12)
    # price-only return would miss the dividend
    price_only = spy.open.iloc[t + 22] / spy.open.iloc[t + 1] - 1 - 0.0252 * 21 / 252
    assert got > price_only
    assert labels.loc[(spy.date[t], "SPY"), "label_end"] == spy.date[t + 22]


def test_last_22_sessions_have_no_label():
    panel = synthetic_panel()
    labels = compute_labels(panel)
    last = sorted(panel.date.unique())[-22:]
    assert labels.loc[labels.date.isin(last), "fwd_ret_21"].isna().all()
    assert labels.loc[~labels.date.isin(last), "fwd_ret_21"].notna().all()


def test_shuffle_is_refused():
    folds = load_folds()
    data = pd.DataFrame({"date": pd.to_datetime([]), "label_end": pd.to_datetime([]), "fwd_ret_21": []})
    with pytest.raises(ValueError):
        split(data, folds.iloc[0], shuffle=True)


@pytest.mark.skipif(not PANEL.exists(), reason="run scripts/build_dataset.py first")
def test_real_labels_never_reach_2024_and_purge_holds():
    panel = pd.read_parquet(PANEL)
    labels = compute_labels(panel)
    assert labels["label_end"].max() <= pd.Timestamp("2023-12-29")
    assert labels.loc[labels.date >= "2023-11-29", "fwd_ret_21"].isna().all()
    folds = load_folds()
    for _, fold in folds.iterrows():
        for inner in (False, True):
            train, val = split(labels, fold, inner=inner)
            assert train.sum() > 0 and val.sum() > 0
            v0 = labels.loc[val, "date"].min()
            assert labels.loc[train, "label_end"].max() <= v0
            assert labels.loc[train, "date"].max() < v0
    # every validation decision is a month-end and fold 11 stops before the Nov-2023 decision
    _, val = split(labels, folds.iloc[-1])
    assert labels.loc[val, "date"].max() == pd.Timestamp("2023-10-31")
