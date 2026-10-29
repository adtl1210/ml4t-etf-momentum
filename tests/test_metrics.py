import numpy as np
import pandas as pd
import pytest
from statsmodels.stats.multitest import multipletests

from etfmom.metrics import benjamini_hochberg, ic_by_date, ic_by_fold, ic_summary, newey_west_mean, paired_delta_ic

SYMBOLS = ["SPY", "QQQ", "IEF", "TLT", "GLD"]


def cross_section(n_dates: int = 50, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2015-01-01", periods=n_dates)
    df = pd.DataFrame([(d, s) for d in dates for s in SYMBOLS], columns=["date", "symbol"])
    df["label"] = rng.normal(size=len(df))
    return df


def test_perfect_and_reversed_signal():
    df = cross_section()
    df["good"] = df["label"] * 2 + 1
    df["bad"] = -df["label"]
    assert np.allclose(ic_by_date(df, "good", "label"), 1.0)
    assert np.allclose(ic_by_date(df, "bad", "label"), -1.0)


def test_too_few_names_gives_nan():
    df = cross_section()
    df["sig"] = df["label"]
    df.loc[df["symbol"].isin(["SPY", "QQQ", "IEF"]), "sig"] = np.nan  # only 2 names left
    assert ic_by_date(df, "sig", "label").isna().all()


def test_shuffled_label_ic_is_near_zero():
    rng = np.random.default_rng(1)
    df = cross_section(n_dates=2000, seed=2)
    df["sig"] = df["label"]
    df["shuffled"] = rng.permutation(df["label"].to_numpy())
    s = ic_summary(ic_by_date(df, "sig", "shuffled"), lag=5)
    assert s["ci_low"] < 0 < s["ci_high"]


def test_newey_west_wider_than_iid_for_overlapping_series():
    rng = np.random.default_rng(3)
    shocks = rng.normal(size=3000)
    overlapping = pd.Series(np.convolve(shocks, np.ones(21), mode="valid"))  # like 21-day overlapping labels
    iid_se = overlapping.std(ddof=1) / np.sqrt(len(overlapping))
    assert newey_west_mean(overlapping, lag=21)["se_nw"] > 2 * iid_se


def test_ic_by_fold_and_sign_share():
    idx = pd.bdate_range("2013-01-01", "2014-12-31")
    ic = pd.Series(np.where(idx.year == 2013, 0.2, -0.1), index=idx)
    folds = pd.DataFrame({"fold": [1, 2], "start": ["2013-01-01", "2014-01-01"], "end": ["2013-12-31", "2014-12-31"]})
    table = ic_by_fold(ic, folds)
    assert table["mean"].round(6).tolist() == [0.2, -0.1]
    assert table.attrs["pct_folds_same_sign"] == 0.5


def test_paired_delta():
    idx = pd.bdate_range("2020-01-01", periods=300)
    a = pd.Series(0.1, index=idx) + np.random.default_rng(4).normal(0, 0.01, 300)
    b = pd.Series(0.05, index=idx)
    assert paired_delta_ic(a, b, lag=5)["mean"] == pytest.approx(0.05, abs=0.005)


def test_benjamini_hochberg_matches_statsmodels():
    p = pd.Series([0.001, 0.008, 0.039, 0.041, 0.042, 0.06, 0.074, 0.205, 0.212, 0.216],
                  index=[f"f{i}" for i in range(10)])
    ours = benjamini_hochberg(p, alpha=0.05)
    reject, p_adj, _, _ = multipletests(p, alpha=0.05, method="fdr_bh")
    assert np.allclose(ours["p_adj"], p_adj)
    assert ours["reject"].tolist() == reject.tolist()


def test_benjamini_hochberg_keeps_nan_rows():
    out = benjamini_hochberg(pd.Series([0.01, np.nan, 0.5]))
    assert np.isnan(out["p_adj"].iloc[1]) and not out["reject"].iloc[1]
