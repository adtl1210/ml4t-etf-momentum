"""Reconcile vendor (Yahoo snapshot) distributions with the independent sources, 2006-01-03 .. 2023-12-29.

Run from the repo root after scripts/fetch_issuer_distributions.py:
    python scripts/reconcile_distributions.py

Reads the frozen snapshot (data/raw/development, checked by scripts/verify_snapshot.py) and
results/data_quality/distributions/source_<SYMBOL>.csv. Writes, in results/data_quality/distributions/:
  reconciliation.csv   one row per event (vendor and/or source) with status and amount difference
  pay_dates.csv        vendor events with the source's record and payable dates (for the cash engine)
  summary.json         counts per symbol
Offline; never touches holdout dates.
"""
from pathlib import Path
import json

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "data" / "raw" / "development"
DIST = ROOT / "results" / "data_quality" / "distributions"
FIRST, LAST = pd.Timestamp("2006-01-03"), pd.Timestamp("2023-12-29")
SYMBOLS = ["SPY", "QQQ", "IEF", "TLT", "GLD"]
AMOUNT_TOL = 0.001      # USD per share, as in M1's audit
DATE_WINDOW_DAYS = 3    # an event within this many days on the other side is a date mismatch, not a missing event


def vendor_events(symbol: str) -> pd.DataFrame:
    df = pd.read_csv(SNAPSHOT / f"{symbol}_2006_2023.csv", index_col=0)
    df.index = pd.to_datetime(df.index.str[:10])
    cg = df["Capital Gains"] if "Capital Gains" in df else 0.0
    ev = pd.DataFrame({"vendor_amount": df["Dividends"] + cg})
    ev = ev[ev["vendor_amount"] != 0]
    ev.index.name = "ex_date"
    ev = ev.reset_index()
    ev["ex_date"] = ev["ex_date"].astype("datetime64[ns]")
    return ev


def source_events(symbol: str) -> pd.DataFrame:
    path = DIST / f"source_{symbol}.csv"
    if not path.exists():  # GLD: no distributions, so no source file
        empty = pd.DataFrame(columns=["ex_date", "record_date", "payable_date", "source_amount", "source"])
        return empty.astype({"ex_date": "datetime64[ns]", "record_date": "datetime64[ns]",
                             "payable_date": "datetime64[ns]", "source_amount": float})
    df = pd.read_csv(path, parse_dates=["ex_date", "record_date", "payable_date"])
    df = df.astype({"ex_date": "datetime64[ns]", "record_date": "datetime64[ns]", "payable_date": "datetime64[ns]"})
    return df.rename(columns={"amount": "source_amount"})[
        ["ex_date", "record_date", "payable_date", "source_amount", "source"]]


def reconcile(symbol: str) -> tuple[pd.DataFrame, dict]:
    v, s = vendor_events(symbol), source_events(symbol)
    s = s[(s["ex_date"] >= FIRST) & (s["ex_date"] <= LAST)]
    coverage_start = s["ex_date"].min() if len(s) else pd.NaT
    m = v.merge(s, on="ex_date", how="outer", indicator=True).sort_values("ex_date").reset_index(drop=True)
    m.insert(0, "symbol", symbol)
    m["amount_diff"] = m["vendor_amount"] - m["source_amount"]

    def status(r) -> str:
        if r["_merge"] == "both":
            return "match" if abs(r["amount_diff"]) <= AMOUNT_TOL else "amount_differs"
        other = m[(m["_merge"] != r["_merge"]) & (m["_merge"] != "both")]
        near = (other["ex_date"] - r["ex_date"]).abs() <= pd.Timedelta(days=DATE_WINDOW_DAYS)
        if near.any():
            return "date_differs"
        if r["_merge"] == "left_only":
            return "not_covered_by_source" if pd.isna(coverage_start) or r["ex_date"] < coverage_start \
                else "vendor_only"
        return "source_only"

    m["status"] = m.apply(status, axis=1) if len(m) else pd.Series(dtype=str)
    # chronology checks on the source's dates
    m["record_before_ex"] = m["record_date"] < m["ex_date"]
    m["payable_before_record"] = m["payable_date"] < m["record_date"]
    m["pay_lag_days"] = (m["payable_date"] - m["ex_date"]).dt.days
    m = m.drop(columns="_merge")
    counts = m["status"].value_counts().to_dict() if len(m) else {}
    summary = {
        "symbol": symbol, "vendor_events": len(v), "source_events_in_period": len(s),
        "source_coverage_start": None if pd.isna(coverage_start) else str(coverage_start.date()),
        **{k: int(counts.get(k, 0)) for k in
           ["match", "amount_differs", "date_differs", "vendor_only", "source_only", "not_covered_by_source"]},
        "max_abs_amount_diff": None if m["amount_diff"].dropna().empty else round(float(m["amount_diff"].abs().max()), 6),
        "payable_before_record": int(m["payable_before_record"].sum()),
        "record_before_ex": int(m["record_before_ex"].sum()),
        "pay_lag_days_median": None if m["pay_lag_days"].dropna().empty else float(m["pay_lag_days"].median()),
        "pay_lag_days_max": None if m["pay_lag_days"].dropna().empty else int(m["pay_lag_days"].max()),
    }
    return m, summary


def main() -> None:
    parts, summaries = [], []
    for symbol in SYMBOLS:
        m, s = reconcile(symbol)
        parts.append(m)
        summaries.append(s)
        print(s)
    rec = pd.concat([p for p in parts if len(p)], ignore_index=True)
    rec.to_csv(DIST / "reconciliation.csv", index=False, date_format="%Y-%m-%d", lineterminator="\n")
    pay = rec[rec["vendor_amount"].notna()][["symbol", "ex_date", "vendor_amount", "record_date",
                                             "payable_date", "source", "status"]]
    pay.to_csv(DIST / "pay_dates.csv", index=False, date_format="%Y-%m-%d", lineterminator="\n")
    (DIST / "summary.json").write_text(json.dumps({"period": [str(FIRST.date()), str(LAST.date())],
                                                   "amount_tolerance_usd": AMOUNT_TOL,
                                                   "symbols": summaries}, indent=2) + "\n")
    print("Wrote reconciliation.csv, pay_dates.csv, summary.json")


if __name__ == "__main__":
    main()
