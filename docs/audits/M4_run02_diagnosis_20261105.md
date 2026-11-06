# M1 diagnosis of M4 run02 (5 November 2026)

**Status: reproducibility FAIL; holdout remains sealed.** The supplied package is a Linux/Python 3.13 archive rerun with a synthetic Git commit, not an independent GitHub clean clone.

## Canonical source and setup

- Original M1 development execution: local protocol/code commit `e75f432d5a310a0ec553bee665812c97eb5db16e` and `setup.yaml` SHA-256 `7a1fb0d8733f3a8218190d89d87774868eb532fc22e01ba1bcb8dc019e58ea15`. This equals the file preserved as `configs/executed_protocol_e75f432.json` and the hash in `results/m1_v3/receipt.json`.
- Published source snapshot: GitHub branch `m1/outcomes-20261030` at original publication commit `b956b407c75958baef9733d2e8bf0da24b2c6341` (later audit/diagnostic commits on that branch do not alter the model implementation). This is a publication commit after the computation, not the original protocol timestamp.
- The snapshot's current `setup.yaml` SHA-256 is `6ada0b1bf7c8b359838f4d79808875c48753c30ec5a38c7c654f051c29aff54d`. A post-run commit corrected first complete decision metadata from January to February 2007, first inner train count from 33 to 32, and implementation/status wording. The model, trading, costs, risk, gate and selection parameters in the two configs are unchanged. The M4 hash mismatch is therefore real but **does not explain the observed LightGBM divergence**.
- To make the original setup hash directly reproducible from a clean clone, `m1/repro-executed-setup-20261105` restores the preserved executed configuration as the tracked `setup.yaml`. This new branch/commit documents a reproduction setup; it is not the original pre-run commit and does not rewrite the original reference receipt.

## First observed divergence in the supplied run02 output

| Stage | M1 reference | M4 run02 | Assessment |
|---|---|---|---|
| Five raw CSV hashes | Receipt values | Manifest reports all five equal | M4 attestation; raw files not included in package |
| Monthly dataset | 1,005 data rows | Same schema/rows, values within `abs_tol=1e-8`, `rel_tol=1e-12` in the diagnostic | No material dataset difference found |
| 2014 LightGBM trial 1 | Validation MAE `0.03180402312517803`, best iteration 23 | MAE `0.031882483392580006`, best iteration 20 | First substantive disagreement in compared pipeline |
| 2014 chosen LightGBM trial | Trial 1 has lower MAE than trial 0 (`0.031863967598118034`) | Trial 0 has lower MAE than trial 1 | Hyperparameter selection changes |
| First changed prediction | GLD on 2014-01-31: `0.01601663579708368` | `0.015923224551963225` | Model output changes before trading |
| First changed target | 2014-02-28: GLD 50%, QQQ 50% | GLD 50%, TLT 50% | Different trades and path-dependent kill-switch NAV follow |
| LightGBM_kill CAGR | 5.028551% | 1.315012% | Material strategy difference; FAIL |

There are 540 materially changed LightGBM predictions across 2014–2022 (60 each year), and 17 differing `best_iteration` fields across later LightGBM trials. The first changed model choice is 2014. Some later years have changed predictions even where logged trial parameters appear equal, so stopping-round changes alone are not a complete root-cause proof.

The M4 environment uses LightGBM 4.6.0, Optuna 4.8.0, NumPy 2.3.5, pandas 2.2.3 and scikit-learn 1.8.0; M1 pinned 4.7.0, 5.0.0, 2.5.4, 3.0.6 and 1.9.1 respectively on Python 3.14.8/macOS arm64. Version/platform dependence is the leading hypothesis, not established causation. `src/etfmom/models.py` did not change after the original protocol commit.

## Required verification

1. M4 independently clean-clones the new reproduction branch, records its actual commit, installs pinned versions (or records any impossible pin before running), copies the same five raw CSVs, checks their hashes, and runs build/tests/reproduction into a new output directory.
2. M4 retains the whole output folder, environment, commands, exit codes, and comparison. M1 compares `monthly_dataset`, `inner_search`, `predictions`, `targets`, then account files. `scripts/diagnose_repro_diff.py` can locate the first value difference; it does not change the strict 63-file criterion.
3. If exact pins still differ, investigate LightGBM's early-stopping evaluation and final fit on the first failing 2014 fold, then run a reviewed development correction. Do not alter expected outputs to force PASS.
4. M3 records this run and any subsequent protocol/acceptance change with real dates; M5's independent run remains a separate gate. No holdout read or freeze sign-off follows this audit alone.

Evidence: `/Users/luna/Downloads/M4_Rerun_Outputs_Resent/` and the M1 `results/m1_v3/` reference. Local restoration commit `751fbf8`; 27 tests passed on Mac after supplying the already-installed OpenMP library path.
