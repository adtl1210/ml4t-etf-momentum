"""Content fingerprint of a development table, independent of file bytes.

Parquet files written by different pandas/pyarrow versions differ in bytes
(embedded library metadata) even when every value is the same, and a CSV
rewritten by pandas can change the last float digits. This tool hashes the
*values* instead, so two team members can check that they hold the same data
without sending the data itself.

Usage (from the repository root):

    python experiments/final_20261202/content_fingerprint.py FILE [FILE ...] --output fingerprint.json
    python experiments/final_20261202/content_fingerprint.py --compare A.json B.json

Each file gets two hashes:
- ``exact``: floats written with 17 significant digits (bit-for-bit values).
- ``rounded``: floats written with 12 significant digits, which absorbs
  floating-point noise far below a cent (for example the 6e-14 differences of
  the old QQQ round trip) but still catches any real data change.

Rows are sorted by the key columns (date, then symbol/ticker when present) and
columns by name, so row or column order does not change the result. The tool
refuses tables containing dates on or after 2024-01-01 (development only).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HOLDOUT_START = pd.Timestamp("2024-01-01")
KEY_CANDIDATES = ("date", "symbol", "ticker")


def read_table(path: Path) -> pd.DataFrame:
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    if path.suffix == ".csv":
        return pd.read_csv(path)
    raise ValueError(f"{path}: only .parquet and .csv are supported")


def _date_columns(df: pd.DataFrame) -> list[str]:
    cols = [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c])]
    if "date" in df.columns and "date" not in cols:
        cols.append("date")
    return cols


def check_development_only(df: pd.DataFrame, name: str) -> None:
    for col in _date_columns(df):
        values = pd.to_datetime(df[col], errors="coerce")
        if values.dt.tz is not None:
            values = values.dt.tz_localize(None)
        if (values >= HOLDOUT_START).any():
            raise ValueError(f"{name}: column {col!r} has dates on or after 2024-01-01; refusing (development only)")


def canonical(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in _date_columns(out):
        values = pd.to_datetime(out[col], errors="coerce")
        if values.dt.tz is not None:
            values = values.dt.tz_localize(None)
        out[col] = values.dt.strftime("%Y-%m-%d")
    keys = [c for c in KEY_CANDIDATES if c in out.columns]
    out = out[sorted(out.columns, key=str)]
    if keys:
        out = out.sort_values(keys, kind="mergesort")
    return out.reset_index(drop=True)


def _column_text(series: pd.Series, digits: int) -> list[str]:
    if pd.api.types.is_bool_dtype(series):
        return ["" if pd.isna(v) else str(bool(v)) for v in series]
    if pd.api.types.is_float_dtype(series):
        fmt = f"%.{digits}g"
        return ["" if not np.isfinite(v) else (fmt % v if v != 0 else "0") for v in series.to_numpy(dtype=float)]
    if pd.api.types.is_integer_dtype(series):
        # Integers that happen to be stored as floats elsewhere must hash the same.
        return ["" if pd.isna(v) else (f"%.{digits}g" % float(v) if float(v) != 0 else "0") for v in series]
    return ["" if pd.isna(v) else str(v) for v in series]


def table_hash(df: pd.DataFrame, digits: int) -> tuple[str, dict[str, str]]:
    total = hashlib.sha256()
    per_column = {}
    for col in df.columns:
        text = "\x1f".join(_column_text(df[col], digits)).encode("utf-8")
        h = hashlib.sha256(str(col).encode("utf-8") + b"\x1e" + text).hexdigest()
        per_column[str(col)] = h
        total.update(h.encode("ascii"))
    return total.hexdigest(), per_column


def fingerprint(path: Path) -> dict:
    raw = read_table(path)
    check_development_only(raw, str(path))
    df = canonical(raw)
    exact, exact_cols = table_hash(df, 17)
    rounded, rounded_cols = table_hash(df, 12)
    dates = df["date"] if "date" in df.columns else pd.Series(dtype=str)
    return {
        "file": path.name,
        "file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "rows": int(len(df)),
        "columns": [str(c) for c in df.columns],
        "first_date": None if dates.empty else str(dates.min()),
        "last_date": None if dates.empty else str(dates.max()),
        "content_sha256_exact": exact,
        "content_sha256_rounded12": rounded,
        "columns_exact": exact_cols,
        "columns_rounded12": rounded_cols,
    }


def environment() -> dict:
    env = {"python": sys.version.split()[0], "platform": platform.platform(), "pandas": pd.__version__, "numpy": np.__version__}
    try:
        import pyarrow
        env["pyarrow"] = pyarrow.__version__
    except ImportError:
        env["pyarrow"] = None
    return env


def compare(a: dict, b: dict) -> dict:
    """Compare two fingerprint reports (outputs of this tool), file by file."""
    by_name_b = {t["file"]: t for t in b["tables"]}
    result = []
    for ta in a["tables"]:
        tb = by_name_b.get(ta["file"])
        if tb is None:
            result.append({"file": ta["file"], "status": "MISSING_IN_SECOND"})
            continue
        if ta["content_sha256_exact"] == tb["content_sha256_exact"]:
            status = "IDENTICAL_VALUES"
        elif ta["content_sha256_rounded12"] == tb["content_sha256_rounded12"]:
            status = "EQUAL_TO_12_SIGNIFICANT_DIGITS"
        else:
            status = "DIFFERENT"
        differing = sorted(c for c in ta["columns_rounded12"] if ta["columns_rounded12"].get(c) != tb["columns_rounded12"].get(c))
        result.append({
            "file": ta["file"],
            "status": status,
            "file_bytes_identical": ta["file_sha256"] == tb["file_sha256"],
            "rows": [ta["rows"], tb["rows"]],
            "columns_differing_at_12_digits": differing,
        })
    for name in sorted(set(by_name_b) - {t["file"] for t in a["tables"]}):
        result.append({"file": name, "status": "MISSING_IN_FIRST"})
    return {"first": a.get("environment"), "second": b.get("environment"), "tables": result}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="*", type=Path)
    parser.add_argument("--output", type=Path, help="write the JSON report here (refuses to overwrite)")
    parser.add_argument("--compare", nargs=2, type=Path, metavar=("FIRST_JSON", "SECOND_JSON"))
    args = parser.parse_args(argv)

    if args.compare:
        a, b = (json.loads(p.read_text(encoding="utf-8")) for p in args.compare)
        report = compare(a, b)
        ok = all(t["status"] in ("IDENTICAL_VALUES", "EQUAL_TO_12_SIGNIFICANT_DIGITS") for t in report["tables"])
    elif args.files:
        report = {"tool": "content_fingerprint.py", "environment": environment(), "tables": [fingerprint(p) for p in args.files]}
        ok = True
    else:
        parser.error("give files to fingerprint or --compare A.json B.json")

    text = json.dumps(report, indent=2) + "\n"
    if args.output:
        if args.output.exists():
            raise SystemExit(f"{args.output} exists; choose a new name")
        args.output.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
