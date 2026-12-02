# M1 development diagnostics (not final)

These scripts read the previously staged, QQQ-corrected 20-ETF development-only panel and feature files. They refuse any dates in 2024 or later, use `cash_rate=0`, and create a new output directory only. The dataset has outstanding vintage, actions, survivorship and breadth limitations and is not M2 accepted. These runs have no integrated adaptive risk or trading performance. Decisions followed earlier observed development results; no prospective preregistration is claimed.

```
python experiments/final_m1_development/inspect_monthly_folds.py --panel <panel_corrected.parquet> --features <features_monthly_corrected.parquet> --output <new_output_directory>
python experiments/final_m1_development/fit_development_models.py --panel <panel_corrected.parquet> --features <features_monthly_corrected.parquet> --output <another_new_output_directory>
python -m unittest discover -s experiments/final_risk_prototype -v
```

The audit uses the monthly, scheduled-open label implementation in `src/etfmom/labels.py` and the endpoint-purged development fold splitter in `src/etfmom/cv.py`; it never imports archived 21-session labels. The model script uses 24-month prior inner validation for a small specified grid (Ridge alpha 0.1/10/1000; LightGBM minimum child samples 20/60), selects by RMSE, refits on final-fit data, and writes development predictions. Feature preprocessing is fit inside each training fit; LightGBM uses one thread and recorded deterministic settings, not proof of cross-platform equality. Results are not cost-adjusted strategy returns. Receipt hashes and settings must be recorded, and outputs containing data/predictions stay local until their sharing and provenance are reviewed.

Actual run environment and input hashes are in `docs/final_project/evidence/m1_20261202/`. On Apple Silicon, LightGBM can require libomp; use an authorized installed runtime and record its path/version. Prior tests used a Python 3.13 environment and a locally installed library path. Environment portability is not proven.
