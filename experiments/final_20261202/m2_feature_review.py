"""M2 independent review of the 20-ETF candidate snapshot and its 20 diagnostic features (development only).

Run from the repo root after the snapshot steps in experiments/final_20261202/README.md:
    python experiments/final_20261202/m2_feature_review.py

Reads outputs/m2_final_20261201/FINAL_DEV_CANDIDATE_QQQ_CORRECTED_NOT_FROZEN/ and writes
outputs/m2_final_20261201/m2_review/feature_review.json. Computes no label, IC or performance number.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CAND = ROOT / "outputs/m2_final_20261201/FINAL_DEV_CANDIDATE_QQQ_CORRECTED_NOT_FROZEN"
OUT = ROOT / "outputs/m2_final_20261201/m2_review"
CUTS = ["2010-06-30", "2016-03-31", "2019-12-31"]   # differ from M1's 2013-12-31 and 2020-12-31

spec = importlib.util.spec_from_file_location("diag", ROOT / "experiments/final_20261202/build_diagnostic.py")
diag = importlib.util.module_from_spec(spec)
spec.loader.exec_module(diag)
FEATURES = diag.FEATURES


def content_sha(df: pd.DataFrame) -> str:
    """Hash of values, independent of parquet/pyarrow byte layout."""
    return hashlib.sha256(pd.util.hash_pandas_object(df, index=False).values.tobytes()).hexdigest()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    panel = pd.read_parquet(CAND / "panel_corrected.parquet")
    monthly = pd.read_parquet(CAND / "features_monthly_corrected.parquet")
    assert panel["date"].max() < pd.Timestamp("2024-01-01") and monthly["date"].max() < pd.Timestamp("2024-01-01")
    symbols = sorted(panel["symbol"].unique())
    review = {"symbols": symbols, "n_symbols": len(symbols), "panel_rows": len(panel), "monthly_rows": len(monthly),
              "panel_content_sha256": content_sha(panel), "monthly_content_sha256": content_sha(monthly)}

    # 1. Corporate actions inside the candidate universe
    acts = []
    for s in symbols:
        raw = pd.read_csv(CAND / "raw_development" / f"{s}_2006_2023.csv")
        sp = raw[raw["Stock Splits"].fillna(0) != 0]
        acts += [{"symbol": s, "date": d, "factor": f} for d, f in zip(sp["date"], sp["Stock Splits"])]
    review["split_events_in_candidate"] = acts

    # 2. Missingness and first complete month per feature
    feats = monthly[["date", "symbol", *FEATURES]]
    first = {f: str(feats.loc[feats[f].notna(), "date"].min().date()) for f in FEATURES}
    review["missing_by_feature"] = {f: int(feats[f].isna().sum()) for f in FEATURES}
    review["first_month_with_value"] = first
    complete = feats.dropna()
    review["first_month_all_features"] = str(complete["date"].min().date())
    review["complete_rows"] = len(complete)
    review["non_finite_after_warmup"] = int((~np.isfinite(complete[FEATURES].to_numpy())).sum())
    review["rows_per_month_after_warmup"] = sorted(complete.groupby("date").size().unique().tolist())

    # 3. No-future-input checks at three new cut-offs (full panel vs truncated panel)
    full = diag.compute(panel)
    checks = []
    for cut in CUTS:
        part = diag.compute(panel[panel["date"] <= cut])
        a = full[full["date"] <= cut].reset_index(drop=True)
        b = part.reset_index(drop=True)
        same = a.shape == b.shape and np.allclose(a[FEATURES].to_numpy(dtype=float), b[FEATURES].to_numpy(dtype=float),
                                                 rtol=0, atol=1e-12, equal_nan=True)
        checks.append({"cutoff": cut, "rows": len(b), "identical_within_1e-12": bool(same)})
    review["truncation_checks"] = checks

    # 4. Breadth recomputed by hand on three month-ends
    ret = panel.pivot(index="date", columns="symbol", values="ret_cc").sort_index()
    hand = []
    for d in ["2008-10-31", "2015-08-31", "2021-06-30"]:
        d = ret.index[ret.index <= d][-1]
        sub = ret.loc[:d]
        tri = (1 + sub.fillna(0)).cumprod()
        above = (tri.iloc[-1] > tri.iloc[-200:].mean()).mean()
        got = float(full.loc[full["date"] == d, "market_breadth_ma200_all20"].iloc[0])
        hand.append({"date": str(d.date()), "by_hand": round(float(above), 6), "pipeline": round(got, 6),
                     "match": bool(abs(above - got) < 1e-9)})
    review["breadth_hand_checks"] = hand

    # 5. Redundancy on the first training window only (descriptive)
    win = complete[(complete["date"] >= "2007-02-28") & (complete["date"] <= "2009-09-30")]
    rho = win[FEATURES].corr()
    review["pairs_abs_corr_ge_0_9_first_window"] = [
        {"a": a, "b": b, "rho": round(float(rho.loc[a, b]), 3)}
        for i, a in enumerate(FEATURES) for b in FEATURES[i + 1:] if abs(rho.loc[a, b]) >= 0.9]
    review["market_level_features"] = [f for f in FEATURES if feats.groupby("date")[f].nunique().max() <= 1]

    (OUT / "feature_review.json").write_text(json.dumps(review, indent=2) + "\n")
    print(json.dumps({k: v for k, v in review.items() if k not in ("missing_by_feature", "first_month_with_value")}, indent=1))


if __name__ == "__main__":
    sys.exit(main())
