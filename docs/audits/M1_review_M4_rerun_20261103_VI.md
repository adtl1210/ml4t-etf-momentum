# M1 review of M4 development rerun — 03 Nov 2026

**Decision: FAIL / investigation required. Do not sign off reproducibility or open the 2024–2025 holdout.**

## Evidence independently checked by M1

- The submitted `comparison.json` lists 63 reference/output pairs: 12 exact byte matches and 51 failures. Every one of its 63 *reference* SHA-256 values matches the corresponding file in M1 `results/m1_v3/`. This verifies the comparison is against the current M1 reference, not the M4 rerun itself.
- M4 reports 5/5 raw CSV hashes matched, panel build exit 0 with 4,529 sessions / 22,645 rows, and 27 tests passed. The package does not contain the raw CSVs, the generated panel, or the rerun's 63 output files, so M1 cannot independently re-hash those outputs or inspect row-level differences from this package.
- The model process exited 0; the authoritative strict comparison exited 1.
- Rule and Ridge headline CAGR/Sharpe/MDD match numerically to the displayed precision. The 51 failed byte matches therefore must not all be described as substantive model discrepancies. Many are sub-1e-8 formatting or floating-point differences.
- LightGBM is substantively different: strict-overlay CAGR is **5.028551% reference vs 1.315012% M4 rerun**; Sharpe **0.647648 vs 0.267601**; max drawdown **13.7085% vs 15.6089%**. `tables/predictions.csv`, `tables/inner_search.csv`, targets and LightGBM trades also fail. The supplied audit reports 540 changed LightGBM prediction rows, but their actual values/first differing fold are absent.
- M4 used Python 3.13.5 on Linux x86_64, LightGBM 4.6.0, Optuna 4.8.0, NumPy 2.3.5, pandas 2.2.3, scikit-learn 1.8.0. M1 reference used Python 3.14.8 on macOS arm64 and pinned LightGBM 4.7.0, Optuna 5.0.0, NumPy 2.5.4, pandas 3.0.6, scikit-learn 1.9.1. Version/platform differences are plausible causes, **not a proven diagnosis**.
- M4 unpacked the source ZIP and created a synthetic local Git commit. This was not a GitHub clean clone. Operator is recorded as `assistant_for_M4`; human M4 independence is not yet attested.
- Holdout access was not reported.

## Required next run / handoff

1. M4: use a fresh clone of the published `m1/outcomes-20261030` branch at commit `b956b407c75958baef9733d2e8bf0da24b2c6341`, and document the actual clone commit, operator, OS and environment. Place the five raw CSVs whose hashes match `results/m1_v3/receipt.json` in the expected local input directory. Do not use an archive or synthetic commit for the clean-clone claim.
2. M4: install the pinned `requirements.txt` versions where that platform supports them. Record any unavailable pin and the replacement. Run build, tests and `scripts/reproduce_m1.py` into a new empty output directory. Preserve process and comparison exit codes.
3. M4: send the **actual** rerun `run/tables/inner_search.csv`, `run/tables/predictions.csv`, `run/tables/targets.csv`, `run/tables/monthly_dataset.csv`, `run/tables/headline.csv`, plus `comparison.json` and logs. If feasible, include all 63 generated output files. These files let M1 locate the first differing fold, determine whether hyperparameters or fitted values diverged first, and trace trading amplification.
4. M1: compare inner-search rows by year/trial and predicted rows by year/decision/symbol before modifying code or expected outputs. If matching pins remove the divergence, document environment sensitivity. If divergence remains, isolate the first changed feature, Optuna choice, model fit or prediction and issue a reviewed fix with a fresh development rerun.
5. M3: append this failure and subsequent resolution to the decision/exception ledger with actual dates. M5: independent clean-clone verification remains outstanding after a candidate is stable.

**Gate:** no freeze approval, no one-time holdout evaluation, and no final claim of exact reproducibility until the material LightGBM discrepancy is resolved and the independent verification is reviewed. The earlier selection of Rule remains a *development* decision; this failure does not justify changing its reference output or tuning the selection rule.

Source package: `/Users/luna/Downloads/M4_RERUN_AUDIT_PACKAGE/`. Original M1 reference: local `work/m1-current-20261030/results/m1_v3/`; published branch: https://github.com/adtl1210/ml4t-etf-momentum/tree/m1/outcomes-20261030
