# Partial trial inventory and DSR limitation

This is an inventory of recorded activities, not an estimate of independent trials. It is not complete enough to calculate a defensible Deflated Sharpe Ratio (DSR).

- The five-ETF `results/m1_v3/receipt.json` records 187 Ridge inner fits, 44 Optuna trials and 22 final ML fits. These are fits/trials in that run, not 253 independent portfolio hypotheses.
- The 20-ETF `docs/final_project/evidence/m1_20261208/nested_LightGBM_receipt.json` records 33 risk-calibration trials: three candidate risk rules across 11 annual development folds. Folds and candidates share market observations and are dependent.
- Related evidence contains separate Rule, TSMOM, Ridge and LightGBM nested-development receipts, candidate model and feature designs, multiple fee/risk/portfolio comparisons and revisions after earlier development observations. Their overlaps, failed attempts and effective independence have not been comprehensively reconciled.
- The 2024–2025 Rule and TSMOM reruns, model reconstruction and cost sweep reported on 11 December are post-observation diagnostics. They must not be described as pre-registered holdout trials.

The 187 + 44 + 22 + 33 counts refer to different units, snapshots and repeated fits. Summing them to claim an effective number of independent trials would be arbitrary. A defensible DSR requires a documented choice of trial universe, returns or Sharpe distribution for those trials, dependence treatment and full decision ledger. Until those are available, DSR is N/A; the unadjusted bootstrap Sharpe interval and Newey–West IC interval are explicitly conditional and do not repair selection bias.
