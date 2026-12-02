"""Development-only backup candidate audit; no change to official universe."""
from pathlib import Path
import download_audit as audit
base=Path(__file__).resolve().parents[2]/'outputs/m2_final_20261201/backup_candidates_round2'
audit.SYMBOLS=['VTV','VUG']
audit.OUT=base
audit.RAW=base/'raw_development'
audit.LOG=base/'access_audit.json'
raise SystemExit(audit.main())
