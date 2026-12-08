# Holdout readiness assessment — 8 December 2026

**Assessment: NOT READY.** The coordinator requests completion today. This assessment uses existing development artifacts, PR descriptions, the M3 ledger review and synthetic tests. It does not assert a team freeze, a pristine holdout or a new holdout evaluation. No 2024–2025 market data were read for this assessment. Operator: M1/coordinator with AI; checks below are not independent M4/M5 verification.

## Repository and team evidence

- GitHub `main` at `05a289dd459d7b3c601abfdd624082ad9b9f0804` contains M3's review in the merged [PR #20](https://github.com/adtl1210/ml4t-etf-momentum/pull/20). M3 reviews the candidate rules but lists unresolved implementation and data questions; it is not acceptance of a final frozen protocol.
- [PR #18](https://github.com/adtl1210/ml4t-etf-momentum/pull/18) is closed without merge. Its head `845829b85ba9aeb6f7339af4aec9f877a0656185` contains exploratory monthly labels/folds, Rule/TSMOM/ML decision lists and synthetic adaptive-account logic. It is not the main engine and does not evaluate a real adaptive account.
- [PR #19](https://github.com/adtl1210/ml4t-etf-momentum/pull/19) is closed without merge. M2 reports 24/24 repeat Yahoo downloads byte-identical, extra truncation tests and a dividend source reconciliation. Its pay-date receipt records 1,255 events usable under that branch's filters and 189 unavailable/restricted. This is evidence of partial reconciliation, not verification of vendor history as PIT; issuer/vendor unit differences are inferred, not independently certified.
- The user's previously selected **primary** comparison retains every dividend claim outside buying power. M2's broader partial-pay-date release is a sensitivity or a proposed changed policy until explicitly adopted consistently and development rerun; it must not silently replace the primary accounting.
- The project spreadsheet's final section still records F01 blocked, F02–F05 in progress, F08/F09 pending and F10 blocked. Its notes date from 2 December and do not reflect all later GitHub evidence; lack of an updated cell is not proof nobody worked.

## Coordinator decision — recorded 8 December

When a recovery step has not met its 95% completion condition and the new monthly signal selects different ETFs, keep the current recovery level, update the ETF selection at the monthly rebalance, and record the new USD targets to check at the next monthly decision. This is the coordinator's decision on 8 December, after earlier development results were seen, and must be added to the actual append-only ledger after team review. It does not retrospectively freeze the protocol. Exact 95% uses prior target dollars, includes the effect of market price moves, and requires no pending old buy after cancellation. An empty current eligible set must not advance the ramp.

## Work performed today

In a separate synthetic working copy of PR #18, the prototype was changed to block advancement when the current month has no eligible ETF, even if prior targets were met. A hard-stop comparison on NAV versus 80% of peak was added to avoid a floating-point miss at exactly 20%. Added tests exercise both cases: 12 synthetic account/calibration tests and 23 risk/recovery tests passed on this Mac. This is a prototype fix, not integration into the actual backtest, formal M3 signoff, or an independent rerun. Prior experiment outputs and existing `setup.yaml` are untouched.

## Remaining gates

1. **Exposure:** M3's ledger identifies prior M2 raw-data/adjusted-ratio exposure and has pending individual confirmations. On 8 December the coordinator said they are not sure whether all five individually confirmed. Obtain the actual statements; if exposure cannot be reconstructed, disclose uncertainty and ask the professor how to label the evaluation. Do not claim all holdout prices were never accessed.
2. **Protocol and data:** official `setup.yaml` on `main` is the previous 5-ETF fixed-latch protocol; no reviewed final 20-ETF configuration with chosen candidates, re-entry edge cases, exact data snapshot, costs, dividend policy, boundaries and freeze exists. Close or explicitly qualify M3's remaining questions. M2 partial pay-date data are on an unmerged branch and cannot silently change primary accounting.
3. **Execution and calibration:** adaptive accounting is synthetic-only; real-data ingestion, valid time-causal market features, continuous account state across outer walk-forward folds, correct US settlement including T+1, nested A/B/C candidate selection and end-to-end tests remain incomplete. Model targets, splits, individual share units, dividend receivables and execution ordering require review.
4. **Reproducibility:** the earlier M4 rerun was not a direct clean clone and failed strict byte comparison (12/63); a separate M2 clean-Windows reproduction matched 43/63 by value but all 20 LightGBM differences persisted. Neither is independent final 20-ETF adaptive verification. Preserve sources and compare inputs/intermediates before drawing a cause.
5. **Freeze and evaluation:** lock an actual reviewed executable configuration and input hashes before using the test, document the exposure decision and run authority, confirm a guarded one-shot process and state/valuation boundaries, and record results without tuning on them. The existing holdout downloader remains locked and no real one-shot runner has been demonstrated.

If these gates cannot be satisfied honestly today, present the already observed 2013–2023 development comparison and the limitations as such. Presentation urgency does not convert a prototype, a revised snapshot or an unverified period into a frozen, independent test.
