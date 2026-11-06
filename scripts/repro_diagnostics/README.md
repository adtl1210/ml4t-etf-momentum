# Development-only 2014 diagnostic tools

These tools replay one observed development fold. Each call fits 17 Ridge and four LightGBM inner candidates plus two final models; record it before execution. It is a post-result numerical investigation, not independent validation or model selection. The scripts reject monthly dates from 2024 onward and never download data. They require the frozen development snapshot or a separately supplied development-only monthly CSV; output paths must not already exist.

Example, after recording intent and setting up the environment:

```bash
python scripts/repro_diagnostics/probe_raw_parser_2014.py high results/diagnostic_raw_high.json
python scripts/repro_diagnostics/probe_raw_parser_2014.py round_trip results/diagnostic_raw_roundtrip.json
python scripts/repro_diagnostics/probe_m4_serialized_monthly.py results/m1_v3/tables/monthly_dataset.csv results/diagnostic_monthly_high.json high
python scripts/repro_diagnostics/probe_m4_serialized_monthly.py results/m1_v3/tables/monthly_dataset.csv results/diagnostic_monthly_roundtrip.json round_trip
```

These scripts were moved into the repository after their 6 November experiments; this publication is not a preregistration. Compare all fields in results, not only the best trial. The M4 original run operated on an in-memory dataset; re-reading its saved CSV does not establish its in-memory data or uniquely explain its discrepancy. See `docs/audits/HOLDOUT_READINESS_20261106_EN.md` and the research ledger.
