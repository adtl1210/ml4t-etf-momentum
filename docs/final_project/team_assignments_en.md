# Final project handoff and assignments — 2 December 2026

**Presentation:** 8 December 2026, as stated by the coordinator.  
**Status:** development prototype, not final; the team has five members and two coders. Assignments below are proposed; they are not evidence that any other member has already performed or accepted them. Do not backdate decisions or overwrite old results.

## M1 — model and backtest (coder; coordinator)

Own integration of the 20-equity data and monthly labels/folds, the Rule / Ridge / LightGBM ladder, TSMOM comparison, risk state machine and benchmark accounting. The risk calibration and recovery code in `experiments/final_risk_prototype` is synthetic only, not connected to the account engine. The exploratory Rule20 run uses the old fixed, latched midterm risk; it is not the requested adaptive A/B/C risk. Integrate only after inputs and specification are reviewed; preserve old output. Give M3 exact run IDs, dates, trial history and limitations; give M4/M5 commit and a reproducible command when the implementation is ready.

## M2 — data, features and evidence (coder)

1. Review `data_quality_20261201.md`, the 20-ticker roster and the individual data exceptions. Confirm historical OHLC / share / volume units, distributions, the QQQ Nasdaq correction, and ETF inclusion history as far as evidence allows. No-split during the requested period does not certify other corporate actions or PIT.
2. Verify 20 candidate features, dates, missingness, 20-ETF breadth definition and source availability. Current breadth uses all available tickers, not a frozen liquidity-eligible universe. Hand M1 the schema, hashes, date range, decisions and limitations; no feature selection on holdout.
3. Audit the 115 reconciled payment dates and 1,329 events without validated dates. The coordinator selected all dividends restricted in the primary comparison, partial pay-date release as sensitivity. Do not fabricate payment dates. Identify what can realistically be verified by 4 December and mark the rest unknown.
4. Confirm whether the full 10 November Windows run and in-memory panel still exist; preserve artifacts and environment if available. Do not change historic outputs. Do not place third-party raw data, API credentials or secrets in GitHub; review provider terms.

**M2 handoff:** input and correction receipts, data dictionary, outstanding-issues table and source/permission notes. Local scripts are in `experiments/final_20261202`; market data are intentionally not in Git.

## M3 — governance and methodology (beginner-friendly)

1. Maintain the dated decision and experiment ledger, including the later change to 20 ETFs, development runs already seen, risk choices, benchmark and data limitations. Do not claim prospective preregistration for decisions made after observing results.
2. Get individual statements from all five people on exposure to 2024–2025 strategy outputs and relevant raw data; trace the earlier M2 notebook and incomplete exposure evidence. Coordinator's group-level statement alone is not five attestations. Escalate ambiguity to professor; do not access the holdout to investigate.
3. Draft the risk-state diagram and compare it with implementation and tests: time, threshold, cooldown, signal loss, recovery, 20% hard stop, risk precedence and edge cases. Record unresolved choices and reviewer signoff, without claiming the strategy is implemented.
4. Maintain one decision checklist for candidate data, reproducibility, freeze and evaluation-window status. A deadline is not permission to claim a holdout is pristine or to manufacture a freeze.

**M3 handoff:** dated ledger, exposure-checklist status, reviewer comments and final methodology language.

## M4 — evaluation and independent rerun (beginner-friendly)

1. With M1's help, independently clone the reviewed commit on a separate machine and set up the environment. Record OS/CPU, Python and package versions, commands, input hashes, exit codes, output hashes and comparison files; never edit a reference output to force a pass.
2. Reproduce the 20-ETF diagnostic after data are supplied via an authorized channel and verify the same period, costs and accounting. Compare 13 CSVs using `experiments/final_20261202/compare_rule20_runs.py`; numeric tolerances are diagnostic only. The 13/13 same-Mac repeat reported by M1 is not this independent run.
3. Explain risk and benchmark trade-offs using actual verified outputs: CAGR, Sharpe, max drawdown, exposure, cash, turnover and net costs. The current main comparison holds dividends restricted; SPY cannot reinvest its dividend cash. Do not present this as a realistic total-return benchmark.
4. Investigate Windows/Mac LightGBM divergence with M1 using `windows_macos_diagnostic_vi.md`; collect original Windows intermediate outputs if M2 still has them. Do not claim a root cause until isolated.

**M4 handoff:** rerun log and comparison, benchmark/cost/risk tables, issues and exact figure sources.

## M5 — written report and presentation (beginner-friendly)

1. Build a feedback → change → evidence → limitation tracker: 20-ETF universe, feature audit, TSMOM, benchmark and adaptive risk. Separate implemented results from plans.
2. Assemble report and slide drafts with the instructor's required final format; do not assume the midterm page/slide limits automatically apply to final. Use M1/M4 verified figures with dates and M2/M3 caveats. Reserve slides for what professor asked and what remains untested.
3. Independently follow a clean-clone setup with M4; record every error and hand off screenshots/logs privately, without posting credentials or source datasets.
4. Coordinate final proofreading, citations, visuals and speaking sequence. Check every result against its receipt; never label 2013–2023 development results as holdout or A/B/C risk results.

**M5 handoff:** complete report draft, slide deck draft, reference list, runbook and rehearsal plan.

## Dependencies and proposed schedule

| Target | Owner(s) | Exit / next dependency |
|---|---|---|
| 2–3 Dec | M2 + M3; M5 in parallel | Data/exposure exceptions and feedback tracker ready. M1 can develop synthetic tests concurrently. |
| 3–4 Dec | M1 + M2 + M3 | Reviewed design and development-ready inputs; state remaining approximations explicitly. |
| 4–5 Dec | M1, then M4 | Run the revised development pipeline if ready; preserve all results and send evidence to M4. If not ready, use clearly labeled baseline. |
| 5–6 Dec | M4 + M5 | Independent rerun where possible; compare, document mismatches; produce report/slides draft. |
| 6–7 Dec | All | Review final claims, rehearse, verify deliverables and actual submission requirements. Consider an evaluation only if provenance, review, freeze, and test-window eligibility are genuinely resolved. |
| 8 Dec | All | Presentation; confirm separate report and repository submission deadlines. |

Do not open 2024–2025 merely because these dates are reached. TEJ US data and LSEG access were not available in the tested session. Current snapshot limitations, overlapping ETFs, unknown dividend payment dates and LightGBM cross-platform divergence remain material. If final tests are not ready, present the development evidence and remaining work honestly.
