"""Download the 5 development ETFs (2006-01-01 .. 2024-01-01 exclusive) and record an access report.

Run from the repo root:  python scripts/download_development.py

data/raw/development/ holds the FROZEN input snapshot that every model run uses (hashes in
results/data_quality/audit_20261028/01_input_manifest.json; check with scripts/verify_snapshot.py).
A fresh Yahoo download can never reproduce it byte for byte (Adj Close drifts with new dividends),
so this script never writes there. Each run saves its CSVs to data/raw/downloads/<UTC time>/ and its
report to results/data_quality/reruns/access_<UTC time>_<OS>.json. Compare with scripts/check_rerun.py.

Only on a machine that has no snapshot at all, `--init-snapshot` writes into data/raw/development/;
it refuses if any of the five CSVs already exists there.

The original Mac access record (results/data_quality/five_development_access.json) is never overwritten.
"""
from datetime import datetime, timezone
from pathlib import Path
import argparse
import hashlib
import json
import platform
import sys
import time

import numpy as np
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "results" / "data_quality" / "five_development_access.json"
RERUNS = ROOT / "results" / "data_quality" / "reruns"
SNAPSHOT = ROOT / "data" / "raw" / "development"
DOWNLOADS = ROOT / "data" / "raw" / "downloads"
SYMBOLS = ["SPY", "QQQ", "IEF", "TLT", "GLD"]
START, END_EXCLUSIVE = "2006-01-01", "2024-01-01"
# Same definition as scripts/check_rerun.py: columns that do not drift with the download date
STABLE_COLUMNS = ["Open", "High", "Low", "Close", "Volume", "Dividends", "Stock Splits", "Capital Gains"]


def target_dir(init_snapshot: bool, stamp: str) -> Path:
    if not init_snapshot:
        return DOWNLOADS / stamp
    existing = [s for s in SYMBOLS if (SNAPSHOT / f"{s}_2006_2023.csv").exists()]
    if existing:
        raise SystemExit(f"Refusing --init-snapshot: {existing} already in {SNAPSHOT.relative_to(ROOT)}. "
                         "That folder is the frozen snapshot; download without the flag instead.")
    return SNAPSHOT


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--init-snapshot", action="store_true",
                        help="write into data/raw/development (only if no snapshot CSV exists there)")
    args = parser.parse_args()

    started = datetime.now(timezone.utc)
    stamp = f"{started:%Y%m%dT%H%M%SZ}"
    out = RERUNS / f"access_{stamp}_{platform.system().lower()}.json"
    assert out.resolve() != ORIGINAL.resolve()
    raw = target_dir(args.init_snapshot, stamp)
    RERUNS.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    yf.set_tz_cache_location(str(ROOT / ".cache" / "yfinance"))

    report = {
        "classification": "Development data access and row checks only; not raw/PIT certification",
        "csv_dir": raw.relative_to(ROOT).as_posix(),
        "retrieval_started_utc": started.isoformat(timespec="seconds"),
        "platform": platform.platform(), "python": sys.version.split()[0], "yfinance_version": yf.__version__,
        "holdout_evaluations": 0, "records": [],
    }
    for symbol in SYMBOLS:
        record = {"symbol": symbol, "start_requested": START, "end_exclusive": END_EXCLUSIVE,
                  "auto_adjust": False, "repair": False}
        try:
            df = yf.Ticker(symbol).history(start=START, end=END_EXCLUSIVE, auto_adjust=False, actions=True,
                                           repair=False, timeout=20)
            record["retrieved_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            if df.empty:
                raise ValueError("Empty provider response")
            if str(df.index.max().date()) >= END_EXCLUSIVE:
                raise ValueError("Provider returned dates outside development request")
            path = raw / f"{symbol}_2006_2023.csv"
            df.to_csv(path, lineterminator="\n")  # LF on every OS so file hashes are comparable
            v = df[["Open", "High", "Low", "Close", "Volume"]]
            bad = ((~np.isfinite(v.to_numpy()).all(axis=1))
                   | (~v[["Open", "High", "Low", "Close"]].gt(0).all(axis=1).to_numpy())
                   | v.Volume.lt(0).to_numpy()
                   | v.High.lt(v[["Open", "Low", "Close"]].max(axis=1)).to_numpy()
                   | v.Low.gt(v[["Open", "High", "Close"]].min(axis=1)).to_numpy())
            stable = df[STABLE_COLUMNS].to_csv(lineterminator="\n", float_format="%.6f").encode("utf-8")
            record.update(status="SUCCESS", rows=len(df), columns=list(df.columns), start=str(df.index.min()),
                          end=str(df.index.max()), invalid_ohlcv_rows=int(bad.sum()),
                          duplicate_dates=int(df.index.duplicated().sum()), zero_volume_rows=int(df.Volume.eq(0).sum()),
                          dividend_event_rows=int(df.Dividends.ne(0).sum()),
                          split_event_rows=int(df["Stock Splits"].ne(0).sum()),
                          sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                          stable_sha256=hashlib.sha256(stable).hexdigest())
        except Exception as e:
            record.update(status="ERROR", error_type=type(e).__name__, error=str(e))
        report["records"].append(record)
        print(symbol, record["status"], record.get("rows"), flush=True)
        out.write_text(json.dumps(report, indent=2) + "\n")
        time.sleep(1)
    print(f"CSVs in {raw.relative_to(ROOT)}; report {out.relative_to(ROOT)} (snapshot and original record untouched)")


if __name__ == "__main__":
    main()
