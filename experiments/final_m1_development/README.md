# M1 development diagnostics (not final)

These scripts read the previously staged, QQQ-corrected 20-ETF development-only panel and feature files. They refuse any dates in 2024 or later, use `cash_rate=0`, and create a new output directory only. The dataset has outstanding vintage, actions, survivorship and breadth limitations and is not M2 accepted. These runs have no integrated adaptive risk or trading performance. Decisions followed earlier observed development results; no prospective preregistration is claimed.

```
python experiments/final_m1_development/inspect_monthly_folds.py --panel <panel_corrected.parquet> --features <features_monthly_corrected.parquet> --output <new_output_directory>
python experiments/final_m1_development/fit_development_models.py --panel <panel_corrected.parquet> --features <features_monthly_corrected.parquet> --output <another_new_output_directory>
python -m unittest discover -s experiments/final_risk_prototype -v
```

The audit uses the monthly, scheduled-open label implementation in `src/etfmom/labels.py` and the endpoint-purged development fold splitter in `src/etfmom/cv.py`; it never imports archived 21-session labels. The model script uses 24-month prior inner validation for a small specified grid (Ridge alpha 0.1/10/1000; LightGBM minimum child samples 20/60), selects by RMSE, refits on final-fit data, and writes development predictions. Feature preprocessing is fit inside each training fit; LightGBM uses one thread and recorded deterministic settings, not proof of cross-platform equality. Results are not cost-adjusted strategy returns. Receipt hashes and settings must be recorded, and outputs containing data/predictions stay local until their sharing and provenance are reviewed.

Actual run environment and input hashes are in `docs/final_project/evidence/m1_20261202/`. On Apple Silicon, LightGBM can require libomp; use an authorized installed runtime and record its path/version. Prior tests used a Python 3.13 environment and a locally installed library path. Environment portability is not proven.

## Synthetic adaptive account and TSMOM decision diagnostics — 3 December

`adaptive_account.py` integrates the recovery helper with a separate account simulator that **requires synthetic inputs**; it is an integration candidate, not the earlier development engine or final backtest. `calibrate_synthetic.py` demonstrates A/B/C selection on 24 synthetic months with q80 fitted from caller-supplied training observations. It resets each synthetic account, does not perform the full nested walk-forward or continuous outer-account evaluation, and cannot certify the timestamps and exchange calendar supplied by its caller. Review prior-target handling, corporate actions, order timing, state continuity and risk precedence before any real-data integration.

`build_decision_diagnostic.py` prepares exploratory monthly targets for Rule skip-21, full-252 time-series momentum, Ridge and LightGBM from the existing candidate panel and predictions. It produces targets and a separate month/strategy summary, including months with zero selections; it does not simulate a trade or produce a performance statistic. All files and receipts remain subject to data, feature and protocol review. See the dated run log in `docs/final_project/evidence/m1_20261203/`.

Run synthetic integration tests with `python -m unittest discover -s experiments/final_m1_development -v` and legacy risk tests with `python -m unittest discover -s experiments/final_risk_prototype -v`. Do not treat these synthetic tests as independent account-engine signoff or a cost/risk backtest.
