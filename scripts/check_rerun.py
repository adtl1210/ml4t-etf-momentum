"""M2-01: compare a local re-download of the development data with the committed access record.

Run from the repo root after scripts/download_development.py:
    python scripts/check_rerun.py                      # newest folder in data/raw/downloads/
    python scripts/check_rerun.py --csv-dir data/raw/development   # check the frozen snapshot instead

Each run writes its own file: results/data_quality/reruns/check_<UTC time>_<OS>.json.
results/data_quality/windows_rerun.json is the fixed M2-01 record (28/10/2026) and is never overwritten;
its stable_sha256 values are the reference a fresh download should match.
Does not download anything and never touches holdout dates.
"""
from datetime import datetime, timezone
from pathlib import Path
import argparse
import hashlib
import json
import platform

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "data" / "raw" / "development"
DOWNLOADS = ROOT / "data" / "raw" / "downloads"
ORIGINAL = ROOT / "results" / "data_quality" / "five_development_access.json"
M2_01 = ROOT / "results" / "data_quality" / "windows_rerun.json"
RERUNS = ROOT / "results" / "data_quality" / "reruns"
HOLDOUT_START = pd.Timestamp("2024-01-01")

# Columns that do not depend on the download date. Adj Close is excluded on purpose:
# Yahoo back-adjusts it with every dividend paid up to the day of download.
STABLE_COLUMNS = ["Open", "High", "Low", "Close", "Volume", "Dividends", "Stock Splits", "Capital Gains"]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def stable_sha256(df: pd.DataFrame) -> str:
    """Hash of the download-date-independent columns, serialised identically on every OS."""
    text = df[STABLE_COLUMNS].to_csv(lineterminator="\n", float_format="%.6f")
    return sha256(text.encode("utf-8"))


def default_csv_dir() -> Path:
    runs = sorted(p for p in DOWNLOADS.glob("*") if p.is_dir()) if DOWNLOADS.exists() else []
    return runs[-1] if runs else SNAPSHOT


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--csv-dir", type=Path, default=None, help="folder with the five CSVs to check")
    csv_dir = parser.parse_args().csv_dir or default_csv_dir()
    csv_dir = csv_dir if csv_dir.is_absolute() else ROOT / csv_dir

    original = {r["symbol"]: r for r in json.loads(ORIGINAL.read_text())["records"]}
    reference_stable = {r["symbol"]: r["stable_sha256"] for r in json.loads(M2_01.read_text())["records"]}
    records = []
    for symbol, ref in original.items():
        path = csv_dir / f"{symbol}_2006_2023.csv"
        raw_bytes = path.read_bytes()
        df = pd.read_csv(path, index_col=0)
        dates = pd.to_datetime(df.index, utc=True).tz_convert("America/New_York").tz_localize(None)
        if dates.max() >= HOLDOUT_START:
            raise SystemExit(f"{symbol}: local file contains holdout dates; delete it before continuing")

        lf_sha = sha256(raw_bytes.replace(b"\r\n", b"\n"))
        rec = {
            "symbol": symbol,
            "rows": len(df),
            "rows_match": len(df) == ref["rows"],
            "start": str(dates.min().date()),
            "end": str(dates.max().date()),
            "dates_match": str(dates.min().date()) == ref["start"][:10] and str(dates.max().date()) == ref["end"][:10],
            "dividend_rows": int(df["Dividends"].ne(0).sum()),
            "dividend_rows_match": int(df["Dividends"].ne(0).sum()) == ref["dividend_event_rows"],
            "crlf_line_endings": raw_bytes.count(b"\r\n") > 0,
            "sha256_file": sha256(raw_bytes),
            "sha256_lf_normalised": lf_sha,
            "sha256_original": ref["sha256"],
            "sha256_match_after_lf": lf_sha == ref["sha256"],
            "adj_close_over_close_last_day": round(float(df["Adj Close"].iloc[-1] / df["Close"].iloc[-1]), 6),
            "stable_sha256": stable_sha256(df),
        }
        rec["stable_sha256_matches_m2_01"] = rec["stable_sha256"] == reference_stable[symbol]
        records.append(rec)

    summary = {
        "classification": "Re-download comparison against the original Mac access record; development period only",
        "csv_dir": csv_dir.relative_to(ROOT).as_posix(),
        "platform": platform.platform(),
        "pandas_version": pd.__version__,
        "holdout_evaluations": 0,
        "all_rows_and_dates_match": all(r["rows_match"] and r["dates_match"] for r in records),
        "all_stable_sha256_match_m2_01": all(r["stable_sha256_matches_m2_01"] for r in records),
        "explanation": (
            "File hashes differ for two independent reasons. (1) pandas writes CRLF line endings on Windows; "
            "normalising to LF fixes this. (2) Adj Close is back-adjusted by Yahoo for every dividend paid up to "
            "the download date, so it changes whenever a new dividend is paid after 2023-12-29 "
            "(adj_close_over_close_last_day < 1 shows post-2023 dividends are baked in). GLD pays no dividends and "
            "therefore matches exactly after LF normalisation. The project never uses Adj Close; compare "
            "stable_sha256 across team members instead."
        ),
        "records": records,
    }
    now = datetime.now(timezone.utc)
    summary["checked_utc"] = now.isoformat(timespec="seconds")
    RERUNS.mkdir(parents=True, exist_ok=True)
    out = RERUNS / f"check_{now:%Y%m%dT%H%M%SZ}_{platform.system().lower()}.json"
    out.write_text(json.dumps(summary, indent=2) + "\n")
    for r in records:
        print(f"{r['symbol']}: rows {r['rows_match']}, dates {r['dates_match']}, "
              f"sha(LF) match {r['sha256_match_after_lf']}, AdjClose/Close {r['adj_close_over_close_last_day']}, "
              f"stable {r['stable_sha256'][:12]} (matches M2-01: {r['stable_sha256_matches_m2_01']})")
    print(f"Checked {summary['csv_dir']}; wrote {out.relative_to(ROOT)} (fixed records untouched)")


if __name__ == "__main__":
    main()
