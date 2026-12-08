# Development-only exploratory account and benchmark runs — 8 December 2026

**Status: exploratory, after prior outcomes; not accepted, not frozen, not independent and not holdout.** Operator: M1/coordinator with AI on the existing Mac environment. The 20-ETF snapshot is retrospective, provider vintage and corporate-action units are not certified PIT, and M2's later 1,255-pay-date branch remains unmerged. The coordinator's primary convention keeps all dividend claims out of buying power. No 2024–2025 input or evaluation was used.

- Rule20 candidate A v1 plan was written before execution. The run stopped with exit 1 before any account performance output because the earliest 2006 training-month volatility was missing during warm-up. Its original plan remains locally and is published here as `rule_v1_failed_plan.json`. No prior result was overwritten.
- v2 excluded only the initial period before the first valid 21-session volatility; missing volatility after that point still fails. The updated plan was written before the run. `run_rule20_development.py` completed exit 0. From the first 2013-01-31 close decision through 2023-11-30 close it simulated the Rule skip-21 signals with candidate A's 5/10/15 thresholds, the approved recovery candidate, 20% hard stop, 5 bps per filled side, cash 0 and permanently restricted gross dividend claims. q80 was fit on the prior final-fit training period for each year. It is a single candidate diagnostic, not nested A/B/C selection or a strategy chosen for holdout. It does not include Ridge/LightGBM/TSMOM account runs.
- Same-operator structural audit: exit 0, 2,728 NAV rows, 1,213 fills, maximum NAV identity residual below 6e-11, cost 5 bps, no next-open buys following a recorded no-buy/hard-stop/paused close, 11 threshold years. Two no-buy triggers and two recovery starts occurred; no hard-stop day was observed. This audit does not establish PIT, complete order/settlement correctness, causality across all fields or independent reproducibility.
- After observing the v2 development result, the separately planned `run_benchmarks_development.py` completed exit 0, simulating SPY buy-and-hold and monthly equal-weight 20 ETF without risk overlays, on the same valuation dates and restricted-dividend and transaction-cost conventions. These controls use the previous restricted-dividend cash engine while the adaptive candidate uses a separate prototype; account-engine parity has not been established. Same-operator checks of NAV identity and fee arithmetic passed. No paired causal inference or risk-matched comparison is claimed. `benchmark_csv_hashes.json` records hashes; account-level data remain local.

## Results — for internal review only

| Account | CAGR (252-session convention) | Daily Sharpe (cash 0) | Max drawdown | Mean gross exposure |
|---|---:|---:|---:|---:|
| Rule20 candidate A | 5.04% | 0.541 | 16.73% | 62.15% |
| SPY buy-and-hold | 11.92% | 0.798 | 30.81% | 93.07% |
| EqualWeight20 monthly | 10.81% | 0.735 | 32.73% | 92.88% |

All distributions remain receivables and cannot be reinvested, including for SPY. This shared approximation is not a normal total-return comparison. Different engines, exposure, target dates, stop behavior, data vintage and end date limit interpretation. Risk candidate selection, continuous walk-forward validation, M3 review of changed code and M4/M5 reruns are incomplete; do not use these values to choose a holdout strategy or assert an edge.

## Subsequent test update

After adding the separate development-only account wrapper, `python -m unittest discover -s experiments/final_m1_development -q` passed 15 tests, including two wrapper guard/parity tests using the invented-data fixture; `python -m unittest discover -s experiments/final_risk_prototype -q` passed 23 tests. Both exit 0. This is the same Mac and operator, not independent M4/M5 verification. The wrapper explicitly rejects a 2024+ panel, but caller-supplied dates and vendor history still require provenance review.

## Same-operator replay and limited engine-parity checks

The v2 Rule account was replayed in a separate local clone on the same Mac with the identical input snapshot. The four account files NAV, trades, events and thresholds matched byte-for-byte; output `plan.json` and receipt were not expected to match because they contain creation timestamps. See `same_mac_local_clone_compare.json`. This is not a clean clone from GitHub by M4/M5, a different-platform run, or evidence of LightGBM determinism.

Two additional synthetic tests compared the development account against the historical restricted-dividend engine using calm-market scenarios, same close/open timing and fees: one checks equal targets and distributions; another checks volume-limited fills, distributions and a monthly portfolio change. Both matched NAV, cash, receivables and share fills to the stated numerical tolerances. The synthetic development suite now has 17 passing tests. This narrow agreement does not verify parity under actual drawdowns, varied corporate actions, calibration, market gaps or holdout settlement.

Later, the synthetic prototype was given a calendar-only T+1 regime boundary consistent with the legacy index-offset convention. One new synthetic test checks the 2017 and 2024 calendar boundaries, without 2024 price inputs. The simulator's convention releases at the open one session later than T+n settlement; it is not evidence of actual broker rules. The development-only real-data wrapper used for the recorded 2013–2023 runs was not rewritten, so the run plan's code hash remains reproducible. Final synthetic suites: 18 development and 23 risk tests, exit 0.

## Additional model and TSMOM account diagnostics

After the Rule A and benchmark results were observed, the operator ran `run_models_development.py` separately for TSMOM full-252, Ridge and LightGBM with candidate A, the same dates, input snapshot, 5 bps/side, cash 0 and all-dividend-restricted convention. Each run wrote a plan before its own account execution and completed exit 0. `exploratory_comparison.csv` aggregates the six accounts without raw price or prediction series. Each of the three additional accounts passed the same-operator structural audit (exit 0; NAV identity/fee checks; no next-open buys after a no-buy/paused/hard-stop close); the three audit receipts are retained. These runs are post-observation, use the simplified feature/model protocol in the earlier receipts, have no A/B/C candidate selection, and are not a basis for selecting or asserting edge in the holdout. LightGBM's previous cross-platform sensitivity remains unresolved. TSMOM is an absolute 252-session momentum filter combined with top-five ranking; it is not an independent asset-level time-series forecasting model.

## Nested development diagnostics — 8 December

Following earlier observed development outcomes, the operator ran a continuous 2013–2023 development account for each of Rule skip-21, TSMOM full-252, Ridge and LightGBM. For each annual outer fold, A/B/C risk candidates were scored on the same preceding 24-month inner window; 132 candidate trials in total. The outer account remains continuous across years. Each strategy produced its own plan, calibration, receipt and structural audit; all four completed with exit 0 and same-operator structural checks passed. No 2024–2025 prices or strategy results were used.

Ridge and LightGBM model hyperparameters and risk candidates use the same inner validation period, so this is not a separate independent validation of combined selection. The decisions and runs followed previously seen development outputs. Comparison with benchmarks uses a different engine and restricted dividends. The results are exploratory, not an untouched test or a basis for claiming an edge. The 20-ETF dataset and corporate actions lack full PIT certification. M3 must review execution and calibration, and M4/M5 must independently reproduce from the final commit.

Synthetic test suites on this Mac: development 21 passed; risk prototype 23 passed. They are not independent review and cannot establish full PIT or production correctness.
