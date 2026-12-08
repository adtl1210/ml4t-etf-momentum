"""Descriptive single-feature triage for the 20-ETF candidate, pre-2013 training data only.

For each candidate feature: monthly cross-sectional Spearman IC against the
execution-aligned label (next open to the following month's first open, with
distributions on the ex-date; src/etfmom/labels.py), over decisions whose label
ends before the first outer decision of the walk-forward (2013-01-31). Reports
the mean IC with a Newey-West (HAC, 3 lags) 95% interval.

This is a description, not a selection step: no feature is removed or chosen
from it, and it never reads 2013 or later labels. It was run on 8 December
2026, after earlier development results had been observed.

Usage (from the repository root):
    python experiments/final_20261202/m2_feature_triage.py PANEL FEATURES --output OUT.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from etfmom.labels import compute_labels  # noqa: E402

FIRST_OUTER_DECISION = pd.Timestamp("2013-01-31")
HAC_LAGS = 3


def monthly_ic(data: pd.DataFrame, feature: str) -> pd.Series:
    out = {}
    for date, g in data.groupby("date"):
        g = g[[feature, "target"]].dropna()
        if len(g) < 5 or g[feature].nunique() < 2:
            continue
        out[date] = g[feature].rank().corr(g["target"].rank())
    return pd.Series(out, dtype=float)


def hac_mean(ic: pd.Series) -> dict:
    y = ic.to_numpy()
    fit = sm.OLS(y, np.ones((len(y), 1))).fit(cov_type="HAC", cov_kwds={"maxlags": HAC_LAGS})
    mean, se = float(fit.params[0]), float(fit.bse[0])
    return {"mean_ic": mean, "nw_se": se, "ci95_low": mean - 1.96 * se, "ci95_high": mean + 1.96 * se, "t_stat": mean / se if se > 0 else None}


def triage(panel: pd.DataFrame, features: pd.DataFrame) -> list[dict]:
    if panel.date.max() >= pd.Timestamp("2024-01-01") or features.date.max() >= pd.Timestamp("2024-01-01"):
        raise ValueError("holdout dates refused")
    labels = compute_labels(panel)
    labels = labels[labels.label_end < FIRST_OUTER_DECISION]
    data = labels.merge(features, on=["date", "symbol"], how="inner", validate="one_to_one")
    rows = []
    for feature in [c for c in features.columns if c not in ("date", "symbol")]:
        per_date_unique = data.groupby("date")[feature].nunique()
        if (per_date_unique <= 1).all():
            rows.append({"feature": feature, "verdict": "NOT_RANKABLE_SAME_FOR_ALL_ETFS", "months": 0})
            continue
        ic = monthly_ic(data, feature)
        stats = hac_mean(ic)
        if stats["ci95_low"] > 0:
            verdict = "POSITIVE_CI_EXCLUDES_0"
        elif stats["ci95_high"] < 0:
            verdict = "NEGATIVE_CI_EXCLUDES_0"
        else:
            verdict = "INCONCLUSIVE_CI_INCLUDES_0"
        rows.append({"feature": feature, "verdict": verdict, "months": int(len(ic)),
                     "first_decision": str(ic.index.min().date()), "last_decision": str(ic.index.max().date()),
                     "share_positive": float((ic > 0).mean()), **stats})
    return rows


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("panel", type=Path)
    p.add_argument("features", type=Path)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args(argv)
    if a.output.exists():
        raise SystemExit(f"{a.output} exists; refusing to overwrite")
    panel, features = pd.read_parquet(a.panel), pd.read_parquet(a.features)
    rows = triage(panel, features)
    report = {
        "tool": "m2_feature_triage.py",
        "classification": "DESCRIPTIVE_PRE_2013_TRAINING_ONLY_NO_SELECTION",
        "label": "next open to following month's first open, distributions on ex-date, cash 0 (src/etfmom/labels.py)",
        "window": f"decisions with label_end before {FIRST_OUTER_DECISION.date()}",
        "statistic": f"monthly cross-sectional Spearman IC; mean with Newey-West HAC SE, {HAC_LAGS} lags; 95% CI = mean +/- 1.96 SE",
        "inputs_sha256": {a.panel.name: hashlib.sha256(a.panel.read_bytes()).hexdigest(), a.features.name: hashlib.sha256(a.features.read_bytes()).hexdigest()},
        "versions": {"pandas": pd.__version__, "numpy": np.__version__, "statsmodels": sm.__version__ if hasattr(sm, "__version__") else None},
        "holdout_used": False,
        "features": rows,
    }
    a.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for r in rows:
        print(f"{r['feature']:28s} {r['verdict']:32s} " + (f"IC {r['mean_ic']:+.3f} [{r['ci95_low']:+.3f}, {r['ci95_high']:+.3f}] n={r['months']}" if "mean_ic" in r else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
