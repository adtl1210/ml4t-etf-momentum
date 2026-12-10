# LightGBM pre-holdout preparation — 10 December 2026

**Development-only, post-observation, not frozen, no holdout accessed.** This artifact is a preparation for review, not a holdout run, execution instruction or claim of point-in-time certification.

The script validates the selected-LightGBM setup and the existing development review lock, including all six input hashes and nine locked code hashes. It rejects price/feature observations after 29 December 2023 and checks all 20 symbols against XNYS sessions in the development snapshot. It cannot prove original vendor vintages, true corporate action history, or a non-survivorship-biased universe.

- Last model decision used for training: 2023-10-31; latest known label end: 2023-12-01. The 29 December 2023 signal itself is not a labeled observation. No 2024 opening price or future label was used.
- Hyperparameter tuning used 24 prior months, separate from risk selection. Selected LightGBM minimum child samples: 20.
- Risk selection used 25 month-end NAV marks from 2021-10-29 through 2023-10-31, forming 24 NAV-to-NAV returns. The selected candidate is C; this is not a future performance guarantee.
- The review-only 29 December target list is IWN, IYR, IWM, XLK, QQQ. The output explicitly separates unscaled 20% target weights from initial targets after the SPY volatility gate (multiplier 1.0); actual execution, fills, costs and cash availability are unknown.
- Repeating preparation on the same Mac after a metadata-only code change yielded byte-matched model and signal files. This is not independent reproduction and does not resolve the earlier Windows/macOS LightGBM discrepancy.

## Trace and preservation

Local v1 was an earlier preliminary output: its weights were not clearly identified as unscaled and it did not enforce the full session calendar. It is preserved and should not be used. v2 added explicit vol-gated targets and XNYS session checks. v3 moved imports to avoid a test-discovery package collision; v4 records environment versions. The v3 and v4 model/signal files matched byte for byte. Plan and receipt hashes and the environment are recorded with the v4 output; the actual model and per-ETF signal files remain local.

The development test suite passed 34 tests and the risk/recovery suite passed 23 tests on the same machine. The 2024+ account remains unavailable: the T+1 example is synthetic only, there is no holdout-capable runner, source and exposure uncertainties remain, and no final freeze or holdout opening has occurred. The user self-reported not seeing strategy NAV/performance for 2024–2025; this does not establish other participants' or raw-data exposure.
