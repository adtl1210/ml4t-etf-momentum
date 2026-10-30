"""Download the 5 development ETFs (2006-01-01 .. 2024-01-01 exclusive) and record an access report.

Run from the repo root:  python scripts/download_development.py

Every run writes its OWN report: results/data_quality/reruns/access_<UTC time>_<OS>.json.
The original Mac access record (results/data_quality/five_development_access.json) is evidence of the
first download and is never overwritten. Compare a rerun with it via scripts/check_rerun.py.
"""
from datetime import datetime, timezone
from pathlib import Path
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
RAW = ROOT / "data" / "raw" / "development"
SYMBOLS = ["SPY", "QQQ", "IEF", "TLT", "GLD"]
START, END_EXCLUSIVE = "2006-01-01", "2024-01-01"
# Same definition as scripts/check_rerun.py: columns that do not drift with the download date
STABLE_COLUMNS = ["Open", "High", "Low", "Close", "Volume", "Dividends", "Stock Splits", "Capital Gains"]


def main() -> None:
    started = datetime.now(timezone.utc)
    out = RERUNS / f"access_{started:%Y%m%dT%H%M%SZ}_{platform.system().lower()}.json"
    assert out.resolve() != ORIGINAL.resolve()
    RERUNS.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    yf.set_tz_cache_location(str(ROOT / ".cache" / "yfinance"))

    report = {
        "classification": "Development data access and row checks only; not raw/PIT certification",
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
            path = RAW / f"{symbol}_2006_2023.csv"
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
    print("Wrote", out.relative_to(ROOT), "(original record untouched)")


if __name__ == "__main__":
    main()
