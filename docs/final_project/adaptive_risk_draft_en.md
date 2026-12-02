# Adaptive risk design — draft, 2 December 2026

**Later update, 2 December:** the coordinator approved fill-dependent advancement, frozen prior-decision USD targets, and simulated cancellation of residual buys after the 95% condition. See [the dated decision record](m1_recovery_decisions_20261202.md). This document preserves the earlier draft; its statements below about those questions being unanswered and `FULL_PENDING` are historical, not current. Integration and independent review remain pending.

The coordinator approved these candidate rules for testing. They are **not integrated** into the backtest engine, not a final strategy, and not evidence of an edge. Exact final evaluation dates, team signoff and the treatment of all data issues remain open. Previous development results were observed before some choices below.

## Regimes and thresholds

SPY trailing 21-session annualized volatility uses arithmetic total returns known by the decision close. Fit its 80th percentile on month-end training observations for each training window, with at least 24 valid required observations; freeze the percentile for its evaluation period and stop the fold if required data are missing. High-vol regime is strictly greater than the frozen percentile. Fit on pre-inner training only when assessing inner validation; fit on the approved final-fit block for outer evaluation; do not fit on evaluation outcomes.

| Candidate | Low-vol alert / reduce / no-buy | High-vol alert / reduce / no-buy |
|---|---|---|
| A | 5% / 10% / 15% | 5% / 10% / 15% |
| B | 4% / 8% / 12% | 6% / 12% / 18% |
| C | 4.5% / 9% / 13.5% | 5.5% / 11% / 16.5% |

A uses fixed thresholds with the new recovery logic; it is not the old latched midterm strategy. A 20% hard drawdown stop remains higher priority: request full exit at the next executable opportunity and prohibit buying for the rest of that account run. Gaps/constraints can cause losses beyond 20%.

Evaluate high-vol gate multiplier 0.5 and reduced-risk multiplier 0.5 multiplicatively; when both apply the combined multiplier is 0.25 before any recovery multiplier. If reduced risk has not escalated to no-buy and drawdown subsequently falls below the reduction threshold, try restoring the ordinary target at the next monthly rebalance, subject to all other rules.

## No-buy and re-entry

Monitor account high-water drawdown using prior close for next-open action; preserve the continuous account state across fold and year boundaries. When drawdown reaches the active no-buy threshold, block buys but do not liquidate solely because this threshold is met; normal sales and higher-priority risk rules remain. A threshold decrease may trigger no-buy even if NAV is unchanged. A threshold increase does not by itself clear a latched no-buy.

After a trigger, wait three calendar months and evaluate re-entry only at the first eligible monthly decision thereafter. Example: Jan 31 to Apr 30. To release no-buy require drawdown strictly below the active no-buy threshold and both SPY conditions: total-return index above its trailing 200-session average and 63-session total return positive. Execution is next tradable open. Hard stop and other prohibitions override these conditions. If a new no-buy event occurs during recovery, start a new waiting period; merely staying in an existing no-buy state does not restart the clock daily.

Once released, test multipliers 25% → 50% → 100% on successive monthly decisions if recovery conditions persist. If the market signal fails, block buys while ordinary sell/risk rules continue; when it returns and conditions allow, restart at 25% and sell down to the resumed target through normal constraints if necessary. The user has been asked, but has not yet answered, whether advancement requires complete fills and what happens to the SPY signal requirement after reaching 100%; do not decide silently. `experiments/final_risk_prototype/recovery_ramp.py` intentionally fails closed at `FULL_PENDING` until reviewed. Re-entry can remain blocked indefinitely if drawdown cannot recover while the account is all cash.

## Selection and validation

Test A/B/C using the highest net monthly Sharpe on the same 24 consecutive inner-validation months, annualized with sqrt(12), cash 0; missing months or zero volatility invalidate the score. Absolute tolerance 1e-6 defines a Sharpe tie relative to the best score. Within tied candidates, select lowest normalized turnover; ties within 1e-6 choose A→B→C among still-tied candidates. If no candidate has valid Sharpe, use A as a documented fallback. Normalize turnover as total executed buy+sell notional divided by mean daily NAV in the same window. Record all three trials, costs, cash, drawdown and results; do not use the final test to select thresholds.

These rules are prototype inputs. `experiments/final_risk_prototype/` does not create orders, maintain the actual trading account, fit the complete nested walk-forward or evaluate a holdout. M1/M3 must review sequencing, missing-input behavior, signal and price timestamps, split/dividend units and accounting before any claim of final implementation. M4/M5 must independently reproduce the reviewed version.
