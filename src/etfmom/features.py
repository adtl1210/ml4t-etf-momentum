"""M2-04: daily features for the 5-ETF panel.

Every feature on date t uses only rows with date <= t (trailing windows, expanding thresholds, and a
cross-section taken on the same date). The panel comes from scripts/build_dataset.py.

Returns are total returns (ret_cc adds dividends on the ex-date), so bond ETFs are not penalised by
their monthly distributions. Windows require a full history (min_periods = window), so the first
~252 sessions are NaN by construction.
"""
import numpy as np
import pandas as pd

ANN = np.sqrt(252)

FEATURES = [
    "mom_21", "mom_63", "mom_126", "mom_252_skip21", "mom_126_vol",
    "rev_5", "dist_ma200", "rvol_21", "rvol_63", "rvol_ratio_21_63",
    "mdd_63", "beta_spy_126", "corr_spy_tlt_63", "spy_rvol_pct", "cs_rank_mom_126",
]

# Market-level features: identical for all symbols on a given date.
MARKET_FEATURES = ["corr_spy_tlt_63", "spy_rvol_pct"]


def _trailing_return(tri: pd.DataFrame, window: int, skip: int = 0) -> pd.DataFrame:
    """Total return from t-window to t-skip, from a total-return index (rows = dates, cols = symbols)."""
    return tri.shift(skip) / tri.shift(window) - 1


def compute_features(panel: pd.DataFrame) -> pd.DataFrame:
    """Return a long frame (date, symbol, FEATURES...) aligned to the input panel."""
    ret = panel.pivot(index="date", columns="symbol", values="ret_cc").sort_index()
    # Total-return index; a missing session keeps NaN so windows touching it become NaN instead of stitched
    observed = ret.notna()
    observed.iloc[0] = True  # first session has no prior close; the index starts at 1 there
    tri = (1 + ret.fillna(0.0)).cumprod().where(observed)
    log_ret = np.log1p(ret)

    rvol_21 = log_ret.rolling(21, min_periods=21).std() * ANN
    rvol_63 = log_ret.rolling(63, min_periods=63).std() * ANN
    mom_126 = _trailing_return(tri, 126)

    spy, tlt = ret["SPY"], ret["TLT"]
    cov_spy = ret.rolling(126, min_periods=126).cov(spy)
    var_spy = spy.rolling(126, min_periods=126).var()

    # Expanding percentile of SPY 21d vol among its own history up to and including t (no full-sample cutoffs)
    spy_rvol_pct = rvol_21["SPY"].expanding(min_periods=252).rank(pct=True)
    corr_spy_tlt = spy.rolling(63, min_periods=63).corr(tlt)

    wide = {
        "mom_21": _trailing_return(tri, 21),
        "mom_63": _trailing_return(tri, 63),
        "mom_126": mom_126,
        "mom_252_skip21": _trailing_return(tri, 252, skip=21),
        "mom_126_vol": mom_126 / rvol_63,
        "rev_5": -_trailing_return(tri, 5),  # sign flipped: high value = recent loser (reversal candidate)
        "dist_ma200": tri / tri.rolling(200, min_periods=200).mean() - 1,
        "rvol_21": rvol_21,
        "rvol_63": rvol_63,
        "rvol_ratio_21_63": rvol_21 / rvol_63,
        "mdd_63": tri / tri.rolling(63, min_periods=63).max() - 1,
        "beta_spy_126": cov_spy.div(var_spy, axis=0),
        "corr_spy_tlt_63": pd.DataFrame({s: corr_spy_tlt for s in ret.columns}),
        "spy_rvol_pct": pd.DataFrame({s: spy_rvol_pct for s in ret.columns}),
        "cs_rank_mom_126": mom_126.rank(axis=1, pct=True),
    }
    long = pd.concat({name: df.stack(future_stack=True) for name, df in wide.items()}, axis=1)
    long.index.names = ["date", "symbol"]
    long = long.reset_index()[["date", "symbol", *FEATURES]]
    return long.sort_values(["date", "symbol"], kind="stable").reset_index(drop=True)
