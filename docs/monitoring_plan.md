# Monitoring and post-backtest plan

Status: proposed shadow-monitoring design, not an implemented or approved live trading system. Freeze, independent reproduction, data and corporate-action reviews remain open. No live deployment is implied.

## Parity and inputs

M2 verifies frozen snapshot hashes, session dates, volume units, distribution timing and data vintage; M1 compares month-end features, model versions, risk state and target weights with a separately reproduced reference. Log all mismatches with actual discovery time; pause evaluation of affected results while investigating. A shadow period is proposed before any live decision, but its length and pass criteria remain unapproved.

For execution parity, compare matching decision and fill timestamps, prices, costs and shares. Report realized versus simulated net returns with both numerator and denominator; a ratio is undefined or unstable when the simulated return is zero or near zero. Report dollar and basis-point differences in those cases instead of using an arbitrary ratio threshold.

## Rolling diagnostics

| Monitor | Suggested cadence and definition | Response |
|---|---|---|
| Risk and drawdown | Daily NAV, exposure and prior-close risk stage; no reset at fold boundaries | Follow `docs/risk_matrix.md`; log events and operational issues |
| Returns, Sharpe, hit rate, turnover and costs | Daily-return windows of 30, 60 and 90 sessions; label short-window Sharpe as noisy | Investigate deterioration, cost inflation or data errors; thresholds require separate approval |
| Cross-sectional IC | Monthly decision dates using labels only after their exit is observed; report rolling 3, 6 and 12 monthly observations | Report uncertainty and small sample; a 30-day daily IC series is not available from monthly labels |
| Feature drift | Monthly PSI for a fixed, pre-documented set of five features versus a training-only reference; store bins, sample sizes and missing data | PSI 0.10–0.25 is a review flag; >0.25 escalates investigation. These are heuristic flags, not proof of decay or automatic retraining |
| Model and implementation parity | At each monthly rebalance, compare scores, eligibility, ordering, weights, gate threshold and risk state | Investigate a mismatch before using affected outputs; retain logs and input hashes |

## Response and governance

Classify suspected problems as data/implementation error, signal decay, or cost inflation. M1 investigates code and execution, M2 investigates data and corporate actions, M4 checks accounting/cost impacts, and M3 records decisions and actual times. Proposed retraining, fallback, pause, restart or retirement thresholds must be agreed and versioned separately; none changes the already implemented latched drawdown ladder or authorizes resetting it.

The current 5bps all-in assumption is a scenario, not a verified broker schedule or established break-even level. NAV includes gross dividend receivables that are not released into buying power; no realistic payable-date cash simulation is yet established. No 2024–2025 model evaluation is recorded; M2 reports an earlier download through 2025 and the scope of exposure requires audit. Holdout remains locked for evaluation.

## What could break this plan

Small monthly samples, regime changes, data revisions and short-window Sharpe instability can trigger misleading alerts. Distribution payment timing, price vintage and cross-platform LightGBM reproducibility remain unresolved. Monitoring is a plan rather than evidence of live performance.

The earlier draft suggested automatic 30-day resets, T-bill cash, an established 10bps break-even and unapproved automatic retraining. Those statements were corrected on 6 November 2026 to match the current development contract and documented limitations.
