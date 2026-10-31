"""Check that data/raw/development/ holds exactly the frozen input snapshot.

Run from the repo root:  python scripts/verify_snapshot.py
Exit code 0 = all five CSVs match; 1 = missing or different files (do not run models on them).

Reference hashes: results/data_quality/audit_20261028/01_input_manifest.json (M1 audit, 28/10/2026),
the same values as input_csv_sha256 in M1's results/m1_v3/receipt.json. The snapshot is shared inside
the team, never through Git; a fresh Yahoo download will not match it.
"""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "results" / "data_quality" / "audit_20261028" / "01_input_manifest.json"
SNAPSHOT = ROOT / "data" / "raw" / "development"
SYMBOLS = ["SPY", "QQQ", "IEF", "TLT", "GLD"]


def main() -> int:
    expected = {Path(f["path"]).name: f["sha256"] for f in json.loads(MANIFEST.read_text())["files"]}
    ok = True
    for symbol in SYMBOLS:
        name = f"{symbol}_2006_2023.csv"
        path = SNAPSHOT / name
        if not path.exists():
            print(f"MISSING  {name}")
            ok = False
            continue
        got = hashlib.sha256(path.read_bytes()).hexdigest()
        match = got == expected[name]
        ok &= match
        print(f"{'OK     ' if match else 'DIFFERS'}  {name}  local {got[:12]}  frozen {expected[name][:12]}")
    print("Snapshot verified." if ok else
          "Snapshot NOT verified: restore the five frozen CSVs from the team copy (not from a new download).")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
