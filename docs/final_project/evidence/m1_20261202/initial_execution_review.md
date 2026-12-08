# M1/M3 execution and recovery review — 2 December 2026

**Later update:** the coordinator subsequently approved frozen prior-decision USD targets and simulated cancellation after reaching 95%. See `docs/final_project/m1_recovery_decisions_20261202.md`. This file is preserved as the earlier review and does not constitute independent M3 signoff.

**Classification:** working review, performed by M1/coordinator with AI assistance; not an independent M3 approval. Source: project commit `3f15c9aae47dbc3d1f08cbd3a578343fc21e1cc9`. Only synthetic prices were used for the new checks. No holdout was opened. The updated recovery code remains in a separate working copy and is not integrated into the account engine.

## Findings from the actual exploratory account engine

The current Rule20 script imports `experiments/final_20261202/paydate_engine/etfmom/backtest.py`. It receives signals keyed by execution session; signals are made at the previous monthly close. At that next open, desired shares are `floor(prior_close_nav × signal_weight × risk_multiplier / prior_close_price)`. It sells first and then buys at the open, subject to integer shares, lagged 1% ADV capacity, cash, per-name cap and 5 bps per-side cost. It books sale proceeds as a receivable until the applicable settlement lag, while the principal experiment keeps all dividend claims outside buying power. Closing NAV is cash + sale receivables + outstanding dividend claims + closing marked holdings. These are simulation conventions, not verified broker execution or certified point-in-time history.

An outstanding target is represented by a persistent `desired` share count, **not** by an order book. Each following session the engine compares desired with current holdings and retries the difference. The `pending()` function means unsettled sale **cash**, not pending orders. A month-start signal replaces desired quantities. The strict midterm risk controller is latched and cannot implement the planned recovery or A/B/C selection. The history and trade files do not expose full order lifecycle, per-decision cancellation, target version or an explicit prior-decision completion flag.

## Reproduced issue: 95% versus unfilled remainder

With synthetic NAV $100,000, a 20% target, $100 share price, 5 bps cost and a 20% cap, desired holdings are 200 shares, but only 199 can be bought without breaching the cap after fees. Closing value $19,900 is 99.5% of the $20,000 target; the engine continues to desire one more share and repeatedly retries it. If the desired-minus-held quantity is treated as a pending buy, the agreed rule requiring **both** at least 95% and no pending buy never advances. This is a demonstrated accounting interaction, not a market result.

Another synthetic check sets capacity at one share per session and observes four fills over four sessions, showing why a residual buy must not be declared canceled merely because the first session has ended.

## Verification performed

Command from the separate working copy:

```
/Users/luna/Documents/Codex/2026-10-19/referenced-chatgpt-conversation-this-is-an/work/m2-final-venv/bin/python -m unittest discover -s experiments/final_risk_prototype -v
```

**20 tests passed**, including two new account-engine checks and existing synthetic recovery/calibration tests. The first new check verifies 199-share fill, $9.95 cost, 95% completion, persistent desired remainder and NAV identity. The second verifies capacity-limited retries. This was not an independent machine or clean clone, no adaptive end-to-end account was exercised, and these checks do not establish data correctness or historical performance.

## Decisions and integration gates

- The coordinator approved 95% per target ETF, no pending target buys, and no advancement for an empty eligible set. Whether to cancel residual target buys at the monthly decision after reaching 95% is awaiting the coordinator's response; cancellation cannot be silently assumed. A canceled target residual in this engine must be represented by an explicit update to `desired`, with an auditable event, because it has no broker order lifecycle.
- The prototype currently compares marked holdings against frozen prior-decision dollar targets. The coordinator was asked whether to use that interpretation or recompute targets from current NAV. It remains provisional until answered. Specify the role of integer-share rounding, fees, changed target sets and freshness of every price.
- Define precise ordering: close valuation and market/risk information available at the decision; check/record prior target and cancellation; select the next target; execute no earlier than the next session open. Do not use the next open to decide the prior close's signal.
- Risk hard stop, no-buy, sell restrictions and incomplete cancellations must override ramp permission. Existing `StrictKillSwitch` must be replaced or isolated in a new engine, not layered on top while claiming dynamic risk. Preserve continuous state across development folds and account for training-only quantile and candidate selection.
- Add timestamped records for requested targets, holdings, residuals, cancellation, fill status, recovery phase, and reason; account for settlement, distributions and cap after fees. Test gaps, partial fills, missing prices, insufficient cash, changing eligibility, risk escalation and year/fold boundaries. Do not mutate previous runs or train/select on 2024–2025.
- M2 data exceptions and actual input hashes remain required; M3 should independently review this record and chronology. M4/M5 should rerun the reviewed integrated implementation on a separate environment and compare values. No independent signoff is claimed here.

**Current conclusion:** the review has exposed an integration blocker. Recovery has not been plugged into the real-data backtest, and no revised performance should be reported until the conflict and the rest of the execution contract are resolved and tested.
