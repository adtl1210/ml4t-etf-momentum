# Evaluation runner and sole-operator decision — recorded 2026-12-10

## Status

Review-stage implementation; **not a freeze and no real 2024–2025 evaluation has been performed in this work**. The user requested completion today and previously stated that they would work alone because the other members lack the necessary background. They also stated they personally had not viewed strategy NAV/performance for 2024–2025. This does not establish what every other person has seen. The existing research ledger contains prior raw-data and corporate-action exposures.

## Sole-operator procedure

This entry amends the earlier internal M1 + M3 process for a proposed sole-operator run if the user elects to proceed. It does not claim that M3 or an independent reviewer approved anything. A future freeze record must explicitly state `review_mode: USER_AUTHORIZED_SOLE_OPERATOR`, `approved_by: [M1]`, `independent_review_completed: false`, cite this decision and disclose both no independent M3 review and uncertain exposure of other participants. The original team-approval mode remains available and requires exact M1 and M3 entries. Neither mode skips code, inputs, freeze, and one-shot checks.

## Implementation

- The proposed in-memory signal pipeline recomputes 20 causal features, fits the fixed LightGBM candidate at the December 2023 and December 2024 closes on fully completed labels, recomputes the prior-training q80 and supplies monthly signals to a continuous cash account. The 2025 refit uses completed 2024 labels, so this is adaptive walk-forward, not a fixed-model holdout.
- The proposed account uses the same trade, cost, cash, dividend-claim and settlement convention for strategy, SPY buy-and-hold and equal-weight-20 monthly benchmarks. Only the strategy has risk overlays. SPY places one initial opening order; its unfilled portion is canceled so a subsequent price decline does not trigger a new buy. It maintains state across calendar years and marks the last 2025 close without forced sale. The conservative settlement release occurs one session after the corresponding standard T+n rule, and is not broker-certified.
- The file adapter checks the selected 2023 snapshot hash, exact universe, each one-shot vendor file hash, dates, OHLC, volume, distributions and splits. It does not establish point-in-time provenance, absolute prices, pay-date accuracy, distribution completeness or vendor share/volume basis. A missing vendor capital-gains column is interpreted as zero; that is an assumption, not independent proof.
- The review runner requires a matching frozen commit, tag, raw hashes and download receipt. It records evaluation access before loading data, refuses overwrites and computes the strategy and benchmarks without discretionary retuning. An error after reservation requires documented review before another attempt.

## Validation and outstanding gates

Synthetic 20-symbol 2006–2025 inputs have been used to exercise data adapter, annual fit, signals, three accounts, metrics and the complete one-shot runner. The future-invariance checks and component tests are recorded in the test files. On this Mac, the final review suite passed 73 runner/development tests and 29 data tests in the recorded Python environments. Strategy account results matched the existing synthetic risk fixture; both benchmarks matched the previous cash engine on a separate calm synthetic fixture. A same-machine cross-check using real 2006–2023 development prices plus invented later prices reproduced the selected December 2023 symbols and training q80. No real 2024–2025 data were read for these checks.

Critical known limitation: M2's ledger records that prices for five sector ETFs in the 2023 snapshot appear retrospectively adjusted for splits after 2023. The supplied data adapter and account still reject nonzero split events in the requested 2024–2025 input. If such events are present, the run must stop rather than double-adjust shares or invent a basis. The 2023-only XLB Yahoo close was checked against the selected snapshot on 2026-12-10 and matched within 1e-6; this single-date check does not validate the evaluation-period split, volume, or distribution basis.

Still required before real access: complete final review of the data and timing contract, confirm the exact frozen tree and hashes, document the solo review and exposure limits, ensure an appropriate source and a clean tagged checkout, and run the complete final test suite. If source and action checks fail, no performance result should be presented as final.
