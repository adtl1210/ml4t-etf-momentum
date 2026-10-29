"""Research ledger: one row per run in results/run_log.csv, written immediately after the run.

Levels follow the guideline: strategy > trial family > trial > run. Provenance (git commit, dirty flag,
data hash, setup.yaml hash) is captured automatically so M3 can audit every row against `git log`.
"""
from datetime import datetime, timezone
from pathlib import Path
import csv
import hashlib
import subprocess

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "results" / "run_log.csv"
PANEL = ROOT / "data" / "processed" / "panel.parquet"

COLUMNS = [
    "run_id", "timestamp_utc", "strategy", "trial_family", "trial", "description",
    "git_commit", "git_dirty", "data_sha256", "setup_sha256",
    "metric", "value", "gate", "decision", "holdout", "notes",
]


def _git(*args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def panel_sha256() -> str:
    """Content hash of the processed panel (independent of parquet byte layout)."""
    if not PANEL.exists():
        return "missing"
    panel = pd.read_parquet(PANEL)
    return hashlib.sha256(pd.util.hash_pandas_object(panel, index=False).values.tobytes()).hexdigest()


def setup_sha256() -> str:
    return hashlib.sha256((ROOT / "setup.yaml").read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def init_log() -> None:
    if not LOG.exists():
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f, lineterminator="\n").writerow(COLUMNS)


def log_run(trial_family: str, trial: str, description: str, metric: str = "", value: float | str = "",
            gate: str = "", decision: str = "", notes: str = "", holdout: bool = False,
            strategy: str = "etf_momentum_top2") -> str:
    """Append one run and return its run_id. Call right after the run finishes."""
    init_log()
    existing = pd.read_csv(LOG)
    if holdout and existing["holdout"].astype(str).str.lower().eq("true").any():
        raise RuntimeError("Holdout has already been evaluated once; a second evaluation is not allowed")
    run_id = f"R{len(existing) + 1:04d}"
    row = {
        "run_id": run_id,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "strategy": strategy, "trial_family": trial_family, "trial": trial, "description": description,
        "git_commit": _git("rev-parse", "--short", "HEAD"),
        "git_dirty": _git("status", "--porcelain", "--", "src", "scripts", "setup.yaml") != "",
        "data_sha256": panel_sha256()[:16], "setup_sha256": setup_sha256()[:16],
        "metric": metric, "value": value, "gate": gate, "decision": decision,
        "holdout": holdout, "notes": notes,
    }
    with LOG.open("a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n").writerow(row)
    return run_id
