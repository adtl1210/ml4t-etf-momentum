# Final guide review and development replay — 14 December 2026

## Assessment

The instructor's four-page guide requires a once-only sealed holdout, a frozen ML model and non-ML baseline under identical rules, validation/holdout/benchmark headline metrics, search-adjusted DSR based on the actual trial count, PIT checks, and an end-to-end repository rebuild. The 2024–2025 sample has already been observed and its split-basis procedure was amended after data access. It remains exploratory; a repeat or relabel cannot restore an untouched holdout. Instructor adjudication is needed; do not claim an automatic grade or imply permission has been granted.

The earlier report already contains a validation/evaluation/benchmark table, OOF signal ladder, Sharpe and IC uncertainty, rolling Sharpe figure, a feature table, descriptive triage failures, timing limitations and the ledger caveat. Those were not all visible in the slides examined in the shared ChatGPT review. The revised presentation now displays the headline comparison, signal ladder, triage limitation and a hypothesis, while keeping the sample data table and 20 feature names. Development uses annual A/B/C risk selection; the evaluation uses fixed C, so the comparison is descriptive, not identical-protocol evidence.

## What was rerun

On 14 December, one operator on the same Mac replayed the 2013–2023 timing-v2 nested development accounts for Rule_skip21, TSMOM_full252, Ridge and LightGBM using their receipt-verified development panel, features, saved outer decision lists and model-selection receipts. Calibration, NAV, trades and events for each strategy matched the earlier reference byte-for-byte: 16/16 files. New time-stamped plan/receipt files are expected to differ. The four replay receipts and individual hashes are in `results/professor_review_20261214/`. Inner calibration model fits were rerun; previously saved outer predictions and targets were reused. This is not a full from-raw rerun, an independent review, or cross-platform validation; no new holdout performance was calculated.

The post-observation verification script also passed checks against original receipt hashes, reconstructed model hashes, 5 bps results, IC inputs, NAV accounting, fees and the zero-profit bracket. This validates those checks, not data accuracy or trial independence.

## Unresolved requirements

1. The available material does not establish complete point-in-time vintages, unbiased historical membership, or all corporate actions.
2. A complete actual trial count and strategy dependence are not established; illustrative DSR sensitivities cannot stand in for the guide's actual-count DSR.
3. The 2024–2025 evaluation and post-hoc rule comparisons are not a new once-only independent holdout. A new period or alternate treatment needs instructor agreement and a documented pre-access protocol; no new test has been invented.
4. Saved outer predictions were reused, data artifacts are local, and a clean-clone root-level data-to-headline reproduction has not been demonstrated. Prior Windows checks cover fixed-input inference only.
5. The unchanged retrospective universe, missing full PIT evidence, terminal marking and different development/evaluation risk procedures mean the headline comparison is not a controlled same-protocol test. No risk-overlay ablation or risk-matched passive account is claimed.

The revised deck is 12 slides and the report has a cover, 15 main pages and two appendix pages. All historical and post-observation limitations remain disclosed. Instructor-defined upload location and treatment of these exceptions still require confirmation.
