"""Safety gate only: current data/freeze conditions do not permit holdout access."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    c=json.loads((ROOT/'setup.yaml').read_text())
    raise SystemExit('HOLDOUT LOCKED: independent reruns, corporate-action exceptions and team freeze review remain unresolved. No network/data access performed. Implement and review the one-time runner only after these gates close.')
