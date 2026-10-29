"""M2-07: expanding walk-forward splits read from results/folds.csv.

folds.csv already applies the 21-session purge (train_end is the last session whose label ends at or
before the first validation open). split() re-checks it from the label_end column and refuses to run if
any training label reaches into the validation block. Random / shuffled splits are not supported.
"""
from pathlib import Path

import pandas as pd

FOLDS = Path(__file__).resolve().parents[2] / "results" / "folds.csv"


def load_folds(path: Path = FOLDS) -> pd.DataFrame:
    folds = pd.read_csv(path)
    for c in folds.columns:
        if c != "fold" and c != "val_decisions":
            folds[c] = pd.to_datetime(folds[c])
    return folds


def month_end_dates(dates: pd.Series) -> pd.DatetimeIndex:
    """Last session of each month among the given dates (the decision dates)."""
    d = pd.DatetimeIndex(sorted(pd.Series(dates).unique()))
    return pd.DatetimeIndex(pd.Series(d, index=d).groupby(d.to_period("M")).max().to_numpy())


def split(data: pd.DataFrame, fold: pd.Series, inner: bool = False, shuffle: bool = False) -> tuple[pd.Series, pd.Series]:
    """Boolean masks (train, validation) over rows of `data` (needs date, label_end, fwd_ret_21).

    Training rows: every session in [train_start, train_end] with a complete label.
    Validation rows: month-end decision dates in [val_start, val_last_decision] with a complete label.
    inner=True gives the nested-tuning split inside the training window.
    """
    if shuffle:
        raise ValueError("Shuffled financial splits are not allowed")
    if inner:
        train_end, val_start, val_end = fold.inner_train_end, fold.inner_val_start, fold.inner_val_end
        val_last = val_end
    else:
        train_end, val_start, val_end = fold.train_end, fold.val_start, fold.val_end
        val_last = fold.val_last_decision

    has_label = data["fwd_ret_21"].notna()
    train = data["date"].between(fold.train_start, train_end) & has_label
    decisions = month_end_dates(data["date"])
    val = data["date"].isin(decisions) & data["date"].between(val_start, val_last) & has_label

    leak = data.loc[train, "label_end"].max()
    if pd.notna(leak) and leak > val_start:
        raise RuntimeError(f"Purge violated: a training label ends {leak.date()} after validation start {val_start.date()}")
    return train, val
