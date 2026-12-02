"""Probe four backup US-equity ETFs; do not change the 20-ETF roster."""
from pathlib import Path
import download_audit as audit
base=Path(__file__).resolve().parents[2]/'outputs/m2_final_20261201/backup_candidates'
audit.SYMBOLS=['IWB','IWN']
audit.OUT=base
audit.RAW=base/'raw_development'
audit.LOG=base/'access_audit.json'
raise SystemExit(audit.main())
