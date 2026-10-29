"""M2-06: write results/folds.csv from setup.yaml and the session calendar of the panel.

Run from the repo root:  python scripts/make_folds.py

Purge rule (21 sessions): a training row at session t has a label window open(t+1) -> open(t+22).
It is kept only if t + 22 <= v, where v is the first session of the block it must not touch, i.e. its
label ends at or before the block's first open. That drops the last 21 sessions before each block.
"""
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
cfg = yaml.safe_load((ROOT / "setup.yaml").read_text())
PURGE = cfg["protocol"]["purge_sessions"]
HORIZON = cfg["label"]["horizon_sessions"]
TRAIN_START = pd.Timestamp(cfg["protocol"]["train_start"])
VAL_YEARS = range(2013, 2024)
INNER_YEARS = 2


def last_kept_before(sessions: pd.DatetimeIndex, block_start: pd.Timestamp) -> pd.Timestamp:
    v = sessions.get_indexer([block_start])[0]
    return sessions[v - PURGE - 1]


def main() -> None:
    panel = pd.read_parquet(ROOT / "data" / "processed" / "panel.parquet", columns=["date"])
    sessions = pd.DatetimeIndex(sorted(panel["date"].unique()))
    month_ends = pd.Series(sessions, index=sessions).groupby(sessions.to_period("M")).max()

    rows = []
    for k, year in enumerate(VAL_YEARS, start=1):
        in_year = sessions[sessions.year == year]
        val_start, val_end = in_year[0], in_year[-1]
        decisions = month_ends[(month_ends >= val_start) & (month_ends <= val_end)]
        # A decision needs its full 21-session label inside the development data
        complete = [d for d in decisions if sessions.get_indexer([d])[0] + HORIZON + 1 < len(sessions)]
        inner_start = sessions[sessions.year == year - INNER_YEARS][0]
        rows.append({
            "fold": k,
            "train_start": TRAIN_START.date(),
            "train_end": last_kept_before(sessions, val_start).date(),
            "val_start": val_start.date(),
            "val_end": val_end.date(),
            "val_first_decision": complete[0].date(),
            "val_last_decision": complete[-1].date(),
            "val_decisions": len(complete),
            "inner_train_end": last_kept_before(sessions, inner_start).date(),
            "inner_val_start": inner_start.date(),
            "inner_val_end": sessions[sessions < val_start][-PURGE - 1].date(),
        })
    folds = pd.DataFrame(rows)
    out = ROOT / "results" / "folds.csv"
    folds.to_csv(out, index=False, lineterminator="\n")
    print(folds.to_string(index=False))
    print("Wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
