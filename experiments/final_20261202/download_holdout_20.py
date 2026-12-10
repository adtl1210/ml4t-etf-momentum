"""One-shot download of the 2024-2025 holdout for the frozen 20-ETF universe.

LOCKED until the team freeze. Do not run this before task G-02 (freeze) is
recorded in the research ledger. It performs NO network access unless every
gate below passes, and it reserves its single use on disk BEFORE contacting
the data vendor, so a crash or a second attempt cannot silently download again.

Gates, all required:
1. ``--freeze-record`` points to the team's freeze record (JSON) with:
   ``freeze_tag``, ``freeze_commit``, ``setup_version``, ``universe`` (20 unique
   tickers), ``development_raw_sha256`` ({file name: sha256}) and
   ``approved_by`` (list naming at least M1 and M3), or the explicitly
   documented user-authorized sole-operator mode with no M3 signoff claimed.
2. The git tag ``freeze_tag`` exists and points to ``freeze_commit``; the
   checkout is exactly that commit with no uncommitted changes to tracked files.
3. The development raw files named in the record exist under ``--dev-raw-dir``
   and their sha256 match the record (the holdout extends the frozen data).
4. ``--confirm`` equals the exact sentence in ``CONFIRM_TEXT``.
5. No access record exists yet at ``--access-record`` and the output directory
   does not exist (single use; never overwrites).

The download covers 2024-01-01 to 2025-12-31 (end exclusive 2026-01-01), drops
``Adj Close``, and writes one CSV per ticker plus a receipt with hashes, row
checks and environment. It does not open, print or summarise any price.

Usage, from the repository root, only after the freeze:

    python experiments/final_20261202/download_holdout_20.py \
        --freeze-record results/holdout/freeze_record.json \
        --dev-raw-dir <frozen development raw_development folder> \
        --confirm "<CONFIRM_TEXT>"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
START = "2024-01-01"
END_EXCLUSIVE = "2026-01-01"
CONFIRM_TEXT = "I confirm the team freeze is recorded and this is the single holdout download"
DEFAULT_ACCESS = ROOT / "results/data_quality/holdout_access_20.json"
DEFAULT_OUT = ROOT / "outputs/holdout_20"
REQUIRED_FIELDS = ("freeze_tag", "freeze_commit", "setup_version", "universe", "development_raw_sha256", "approved_by", "protocol_path", "protocol_sha256", "selected_manifest_sha256")
REQUIRED_COLUMNS = ["Open", "High", "Low", "Close", "Volume", "Dividends", "Stock Splits"]


class GateError(SystemExit):
    """A gate failed; nothing was downloaded."""


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


# ----------------------------------------------------------------- gates
def load_freeze_record(path: Path) -> dict:
    if not path.is_file():
        raise GateError(f"HOLDOUT LOCKED: freeze record {path} not found. Record the team freeze (G-02) first.")
    record = json.loads(path.read_text(encoding="utf-8"))
    missing = [f for f in REQUIRED_FIELDS if not record.get(f)]
    if missing:
        raise GateError(f"HOLDOUT LOCKED: freeze record lacks {', '.join(missing)}")
    universe = record["universe"]
    if len(universe) != 20 or len(set(universe)) != 20 or not all(isinstance(s, str) and s.isupper() for s in universe):
        raise GateError("HOLDOUT LOCKED: universe must be 20 unique upper-case tickers")
    approvers = record["approved_by"]
    if not isinstance(approvers, list) or not all(isinstance(a, str) for a in approvers):
        raise GateError("HOLDOUT LOCKED: invalid approver list")
    if record.get("review_mode") == "USER_AUTHORIZED_SOLE_OPERATOR":
        required_limits = {"no_independent_M3_review", "other_participant_exposure_unknown"}
        if (approvers != ["M1"] or record.get("independent_review_completed") is not False or
            not required_limits.issubset(set(record.get("limitations_acknowledged", []))) or
            not record.get("solo_review_decision_reference")):
            raise GateError("HOLDOUT LOCKED: incomplete sole-operator disclosure")
    elif not {"M1", "M3"}.issubset(set(approvers)):
        raise GateError("HOLDOUT LOCKED: freeze record must be approved by M1 and M3")
    return record


def check_frozen_code(record: dict, git: Callable[..., str] = run_git) -> None:
    try:
        tag_commit = git("rev-list", "-n", "1", record["freeze_tag"])
        head = git("rev-parse", "HEAD")
        dirty = git("status", "--porcelain", "--untracked-files=no")
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        raise GateError(f"HOLDOUT LOCKED: cannot verify freeze tag ({exc})")
    if tag_commit != record["freeze_commit"]:
        raise GateError("HOLDOUT LOCKED: freeze tag does not point to the recorded freeze commit")
    if head != record["freeze_commit"]:
        raise GateError("HOLDOUT LOCKED: checkout is not the frozen commit")
    if dirty:
        raise GateError("HOLDOUT LOCKED: tracked files have uncommitted changes")


def check_protocol(record: dict) -> None:
    protocol = (ROOT / record["protocol_path"]).resolve()
    if not protocol.is_relative_to(ROOT.resolve()) or not protocol.is_file():
        raise GateError("HOLDOUT LOCKED: invalid protocol path")
    if sha(protocol) != record["protocol_sha256"]:
        raise GateError("HOLDOUT LOCKED: protocol hash mismatch")


def check_development_inputs(record: dict, dev_raw_dir: Path) -> None:
    expected = record["development_raw_sha256"]
    required_names = {symbol + "_2006_2023.csv" for symbol in record["universe"]}
    if not isinstance(expected, dict) or set(expected) != required_names:
        raise GateError("HOLDOUT LOCKED: frozen hashes must cover exactly 20 universe files")
    for name, digest in expected.items():
        path = dev_raw_dir / name
        if not path.is_file():
            raise GateError(f"HOLDOUT LOCKED: development file {name} missing in {dev_raw_dir}")
        if sha(path) != digest:
            raise GateError(f"HOLDOUT LOCKED: development file {name} differs from the frozen hash")


def reserve(access_record: Path, out_dir: Path, record: dict) -> dict:
    if access_record.exists():
        raise GateError(f"HOLDOUT ALREADY USED: {access_record} exists. The holdout may be downloaded only once.")
    if out_dir.exists():
        raise GateError(f"HOLDOUT ALREADY USED: {out_dir} exists; refusing to overwrite.")
    access_record.parent.mkdir(parents=True, exist_ok=True)
    receipt = {
        "status": "RESERVED_BEFORE_NETWORK",
        "reserved_utc": now(),
        "freeze_tag": record["freeze_tag"],
        "freeze_commit": record["freeze_commit"],
        "setup_version": record["setup_version"],
        "review_mode": record.get("review_mode", "TEAM_M1_M3"),
        "approved_by": record["approved_by"],
        "independent_review_completed": record.get("independent_review_completed"),
        "limitations_acknowledged": record.get("limitations_acknowledged", []),
        "requested_start": START,
        "requested_end_exclusive": END_EXCLUSIVE,
        "excludes_adjusted_close": True,
        "prices_printed_or_summarised": False,
        "records": [],
    }
    # 'x' mode: fails if another process created the file in the meantime.
    with access_record.open("x", encoding="utf-8") as fh:
        fh.write(json.dumps(receipt, indent=2) + "\n")
    out_dir.mkdir(parents=True)
    return receipt


# ----------------------------------------------------------------- download
def yahoo_fetch(symbol: str) -> pd.DataFrame:  # pragma: no cover - network
    import yfinance as yf
    return yf.Ticker(symbol).history(start=START, end=END_EXCLUSIVE, auto_adjust=False, actions=True, repair=False, timeout=25)


def clean(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty:
        raise ValueError("Empty response")
    idx = pd.DatetimeIndex(frame.index)
    if idx.tz is not None:
        idx = idx.tz_convert("America/New_York").tz_localize(None)
    idx = idx.normalize()
    if idx.min() < pd.Timestamp(START) or idx.max() >= pd.Timestamp(END_EXCLUSIVE):
        raise ValueError("Date outside the holdout window")
    if idx.duplicated().any():
        raise ValueError("Duplicate dates")
    missing = [c for c in REQUIRED_COLUMNS if c not in frame]
    if missing:
        raise ValueError("Missing columns: " + ",".join(missing))
    out = frame.drop(columns=["Adj Close"], errors="ignore").copy()
    out.index = idx
    out.index.name = "date"
    return out.sort_index()


def download(record: dict, receipt: dict, access_record: Path, out_dir: Path,
             fetch: Callable[[str], pd.DataFrame] = yahoo_fetch) -> dict:
    def save() -> None:
        access_record.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

    receipt["status"] = "IN_PROGRESS"
    receipt["started_utc"] = now()
    receipt["environment"] = {"python": sys.version.split()[0], "platform": platform.platform(), "pandas": pd.__version__, "numpy": np.__version__}
    save()
    for symbol in record["universe"]:
        rec = {"symbol": symbol, "status": "ERROR", "retrieval_started_utc": now()}
        try:
            frame = clean(fetch(symbol))
            o = frame[["Open", "High", "Low", "Close", "Volume"]].apply(pd.to_numeric, errors="coerce")
            bad = (~np.isfinite(o.to_numpy()).all(axis=1)) | (~o[["Open", "High", "Low", "Close"]].gt(0).all(axis=1).to_numpy())
            path = out_dir / f"{symbol}_2024_2025.csv"
            frame.to_csv(path, lineterminator="\n")
            splits = frame.loc[frame["Stock Splits"].fillna(0).ne(0), "Stock Splits"]
            rec.update(status="SUCCESS", rows=int(len(frame)), first_date=str(frame.index.min().date()), last_date=str(frame.index.max().date()),
                       bad_ohlcv_rows=int(bad.sum()), zero_volume_rows=int(o.Volume.eq(0).sum()),
                       dividend_events=int(frame["Dividends"].fillna(0).ne(0).sum()),
                       split_events=[{"date": str(d.date()), "factor": float(v)} for d, v in splits.items()],
                       sha256=sha(path))
        except Exception as exc:  # recorded, never retried silently
            rec.update(error_type=type(exc).__name__, error=str(exc)[:300])
        rec["completed_utc"] = now()
        receipt["records"].append(rec)
        save()
        print(symbol, rec["status"], rec.get("rows", ""), flush=True)
    receipt["success_count"] = sum(r["status"] == "SUCCESS" for r in receipt["records"])
    receipt["status"] = "COMPLETE" if receipt["success_count"] == len(record["universe"]) else "INCOMPLETE_DO_NOT_RETRY_WITHOUT_TEAM_DECISION"
    receipt["completed_utc"] = now()
    save()
    return receipt


def main(argv: list[str] | None = None, fetch: Callable[[str], pd.DataFrame] = yahoo_fetch,
         git: Callable[..., str] = run_git) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--freeze-record", type=Path, required=True)
    parser.add_argument("--dev-raw-dir", type=Path, required=True)
    parser.add_argument("--confirm", default="")
    parser.add_argument("--access-record", type=Path, default=DEFAULT_ACCESS)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)

    if args.confirm != CONFIRM_TEXT:
        raise GateError("HOLDOUT LOCKED: --confirm must be the exact sentence in CONFIRM_TEXT")
    record = load_freeze_record(args.freeze_record)
    check_frozen_code(record, git)
    check_protocol(record)
    check_development_inputs(record, args.dev_raw_dir)
    receipt = reserve(args.access_record, args.output_dir, record)
    receipt = download(record, receipt, args.access_record, args.output_dir, fetch)
    print(receipt["status"], receipt["success_count"], "/", len(record["universe"]))
    return 0 if receipt["status"] == "COMPLETE" else 1


if __name__ == "__main__":
    sys.exit(main())
