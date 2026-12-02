# M1 recovery decisions and work status — 2 December 2026

**Status: candidate development specification.** Decisions below were supplied by the coordinator on 2 December after previous development outcomes were observed. They are not prospective preregistration, team signoff, a backtest result, or independent M3 review. Preserve earlier protocols and outputs. M3 must record the chronology and review this text against the account engine and team decisions.

## Decisions and intended timing

- Risk decisions and target achievement are evaluated from information available through the monthly decision close, and new portfolio orders may execute no earlier than the next trading-session open. Prior position values use shares actually held at that close and that close's prices, not the next open. Record the target version and inputs.
- Freeze each positive ETF target in USD when that target was established in the previous recovery decision. At the next monthly decision, each of those ETFs must have a close-marked value of at least 95% of its own frozen target. Empty targets never establish completion. Prices changing can affect this comparison; no interpolation or missing mark is permitted.
- If all targets meet 95%, at the decision cancel all residual **buy** quantities associated with the old recovery target and confirm cancellation before advancement. Preserve sells and risk actions. This research engine uses desired quantities rather than actual broker orders; cancellation must be logged when the desired share quantity is reset. Any live broker integration would need actual cancellation acknowledgements and must not assume instant cancellation.
- With target completion confirmed and the recovery signal still valid, the next ramp target advances 25% → 50% → 100% at monthly decisions. When the 100% target has been achieved and the other conditions hold, return to normal mode; loss of the recovery signal alone thereafter does not reinstate a buy ban. Ordinary risk rules still apply. A lost recovery signal before completion pauses buying; a later valid signal restarts at 25%. Re-entering no-buy starts the prescribed waiting period, and the hard 20% stop always has priority. No eligible ETF means no automatic advancement.
- No-buy permits risk/ordinary sells, but not new buys. The hard stop requests exit at the next executable opportunity, respecting volume and settlement; an actual loss can exceed 20%. Data or cancellation uncertainty must block advancement, not fabricate success.

## Implementation and verification

`experiments/final_risk_prototype/recovery_ramp.py` contains an isolated helper for cancellation and ramp transitions. It is **not connected** to the actual account, no-buy controller, nested candidate selection, or market data. It models immediate local cancellation of desired quantities only. The old strict latched account engine is not the final adaptive engine. Do not claim F02 complete or run an adaptive-strategy backtest until M1 integrates and tests the full execution sequence, M2 reviews data, and M3 reviews the contract.

On 2 December the synthetic suite passed 23 tests on the coordinator's Mac, including partial-fill retry, capped 199/200-share example, cancellation of residual buys, preservation of sells, incomplete targets, recovery signal loss and hard stop. This is not an independent M4/M5 rerun, complete execution simulation or evidence of a strategy edge.

`experiments/final_m1_development/` contains an exploratory labels/folds audit and isolated Ridge/LightGBM prediction diagnostic. The 20-ETF Yahoo candidate snapshot is not certified PIT, not yet accepted by M2 and was selected retrospectively. Labels cover next-open to following month's next-open, gross ex-date distributions and zero cash rate. Label returns are not identical to the restricted-dividend account's buying-power mechanics. No 21-session target or IRX rate is used. The scripts refuse holdout dates and retain the original data/results.

The 2 December audit created 4,280 labelled rows and 11 annual fold descriptions (last label end 2023-12-01). The separate model diagnostic wrote 5,200 predictions for Ridge and LightGBM, with parameter trials selected by prior inner-validation RMSE, and without transaction costs or a trading backtest. Input hashes, model settings, versions and selection history are in `evidence/m1_20261202/`; local predictions and raw data are not included in Git. This is not unseen holdout or an independently reproduced final result; earlier development results had already been observed. LightGBM cross-platform reproducibility remains unresolved.

## Next actions

1. M3 independently checks and signs off the decision chronology and cancellation/target contract; verify the earlier local review is attributed to M1 with AI, not M3.
2. M2 reviews source, universe, features and corporate-action exceptions; provide accepted input receipt or document remaining limitations.
3. M1 integrates adaptive risk with execution and nested walk-forward selection, then tests timestamping, NAV/cost identity, settlement, partial fills, target changes and missing data. Connect model predictions to a separately versioned account backtest only after review. Preserve the Rule, Ridge, LightGBM and TSMOM comparison and benchmark/cost/risk outputs.
4. M4/M5 independently reproduce the reviewed commit using authorized inputs. Holdout 2024–2025 remains closed until eligibility, data, design, freeze and review are genuinely established.
