"""Locate the first substantive difference between two development run folders.

This is a diagnostic report, not a replacement for reproduce_m1.py's strict gate.
"""
import argparse
import csv
import math
from pathlib import Path


IMPORTANT = [
    "tables/monthly_dataset.csv",
    "tables/inner_search.csv",
    "tables/predictions.csv",
    "tables/targets.csv",
    "tables/headline.csv",
]


def number(value):
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def compare(reference, actual, abs_tol, rel_tol):
    if not actual.exists():
        return "MISSING ACTUAL FILE"
    with reference.open(newline="") as a, actual.open(newline="") as b:
        ref_reader, run_reader = csv.DictReader(a), csv.DictReader(b)
        if ref_reader.fieldnames != run_reader.fieldnames:
            return f"SCHEMA ref={ref_reader.fieldnames} actual={run_reader.fieldnames}"
        columns = ref_reader.fieldnames or []
        from itertools import zip_longest

        for row_number, (left, right) in enumerate(zip_longest(ref_reader, run_reader), 2):
            if left is None or right is None:
                return f"ROW COUNT first unequal CSV line={row_number}"
            for column in columns:
                x, y = left[column], right[column]
                if x == y:
                    continue
                nx, ny = number(x), number(y)
                if nx is not None and ny is not None:
                    if math.isnan(nx) and math.isnan(ny):
                        continue
                    if math.isclose(nx, ny, abs_tol=abs_tol, rel_tol=rel_tol):
                        continue
                context = {k: left[k] for k in ("year", "date", "symbol", "model", "trial") if k in left}
                return f"DIFF line={row_number} context={context} column={column} ref={x!r} actual={y!r}"
    return "VALUES MATCH within stated tolerance (byte identity may still fail)"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("reference", type=Path)
    parser.add_argument("actual", type=Path, help="The rerun's run/ directory")
    parser.add_argument("--abs-tol", type=float, default=1e-8)
    parser.add_argument("--rel-tol", type=float, default=1e-12)
    args = parser.parse_args()
    for name in IMPORTANT:
        ref = args.reference / name
        if not ref.exists():
            print(f"{name}: MISSING REFERENCE FILE")
            continue
        print(f"{name}: {compare(ref, args.actual / name, args.abs_tol, args.rel_tol)}")


if __name__ == "__main__":
    main()
