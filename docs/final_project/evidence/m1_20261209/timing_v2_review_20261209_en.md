# Development timing revision — 9 December 2026

**Exploratory, post-observation, not frozen; no holdout accessed.**

A model-tuning period of 24 prior decision months precedes a separate risk-selection period. Each risk period starts at its first decision close and ends at its 25th month-end NAV, producing 24 consecutive NAV-to-NAV returns. Model and risk periods do not overlap in calendar time; all training labels must end strictly before the subsequent period. Outer-model final fitting uses only labels ending before the first outer decision.

Sampled 80 monthly execution-aligned labels agree with separate arithmetic on the same source snapshot; all 11 fold chronology checks passed. Feature recomputation on prefixes through 2013-12-31 and 2020-12-31 exactly matched the stored corrected monthly feature rows for those prefixes. The data review detects no duplicate date/ticker rows or OHLC range violations in the 20-ETF snapshot; it does not establish source truth, corporate action units, historically available data vintages, or a point-in-time universe.

All four model/risk account runs completed and same-operator structural checks passed, including NAV identities, fees and next-open no-buy violations. No hard-stop day occurred in these real-data development runs, so hard-stop behavior rests on synthetic tests. Four Rule replay files matched on the same Mac and operator; this is not an independent or cross-platform rerun.

| Account | CAGR | Daily Sharpe | Max drawdown | Gross exposure |
|---|---:|---:|---:|---:|
| Rule_skip21 | 6.12% | 0.623 | 17.83% | 62.01% |
| TSMOM_full252 | 3.74% | 0.472 | 15.28% | 51.51% |
| Ridge | 1.17% | 0.263 | 16.58% | 18.96% |
| LightGBM | 8.88% | 0.871 | 12.81% | 65.52% |

Model choice, strategy universe, source snapshot and numerous decisions were made after earlier development outcomes; these are not pristine out-of-sample performance claims. Benchmarks previously evaluated use a separate engine and restricted dividend claims; full accounting parity and cross-platform LightGBM reproducibility are not established.

The draft YAML documents the development implementation and intended holdout boundaries; it is not read by the runner and is not an executable or frozen configuration. Prior individual holdout exposure remains uncertain. Holdout stays sealed until selection, exposure status, executable configuration, input/vintage limits and end-to-end risk/settlement handling are reviewed.
