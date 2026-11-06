# Holdout runner design — draft, 6 November 2026

This is a design for team review, not permission to access 2024–2025 data. The current development labels and `scripts/download_holdout.py` deliberately reject holdout dates. No runnable real-data holdout implementation is introduced in this change.

## Preconditions and freeze

Resolve the reported data exposure and team attestations; complete the data/corporate-action review, independent reruns, documented tolerance decision and checklist; then record team/professor decisions as needed. Commit the execution code and protocol, record immutable Git commit, config, input snapshot hashes, evaluation metrics, dates, dependencies and the identity/authority to perform the single evaluation. Freeze only after those steps; document any residual limitations honestly. A Git merge or passing synthetic test is not a freeze.

## Decisions to specify before implementation

- Account at the development/holdout boundary: independent $100,000 paper account or exact continuation of cash, settled/unsettled lots, receivables, high-water mark and latched risk state. The coordinator has been asked; not yet decided in this document. Regardless of choice, do not reset risk at the 2024/2025 boundary.
- First decision/entry and trading calendar, with feature warmup from pre-evaluation history and no information after each decision close. A December-2023 decision with January-2024 execution needs an explicit boundary convention; training labels remain subject to strict label-end availability.
- Last complete label/position before the fixed evaluation end. Do not fetch a 2026 endpoint silently to complete a December-2025 decision; specify whether it is excluded and how any end-of-window position is marked or closed.
- The selected Rule is the current development candidate; any change to strategy, risk, data, thresholds or selection before freeze must be dated and disclosed. The annual training-only volatility threshold, each refit's availability cutoff, and calibration use must follow a single approved timeline. No future labels or holdout results can affect earlier fits.
- Preserve the 5bps all-in scenario per filled leg, zero cash interest, whole shares, capacity/settlement and existing latched drawdown ladder unless a separately documented protocol change is approved. Specify verified corporate-action and dividend cash treatment; do not imply unverified payout cash is investable.
- State whether evaluation includes the same benchmark accounts and report their different risk controls. Predeclare target metrics, output set and handling of incomplete or missing data.

## One-evaluation and failure handling requirements

Before any real-data read or result exposure, a reviewed implementation should reserve a unique evaluation ID using an atomic, durable one-shot state, bind it to the freeze identifier and manifest, and fail closed on duplicate or concurrent attempts. The record must identify code and inputs without printing holdout values. Define access control, crash recovery, who may inspect outputs and whether a failed attempt exposed data. Never erase a reservation to create a fresh-looking attempt. An independently agreed audit decision is needed before any retry after access or output exposure; a reproducibility check must not become a fresh model-selection opportunity.

The runner should fail before fitting on missing snapshot hashes, dirty code, unapproved freeze, incorrect calendar, unavailable corporate actions, future label boundaries or existing evaluation state. Save commands, environment, operator, exit codes, input hashes, selected strategy, account assumptions and output hashes; keep raw data out of Git and preserve evidence. Test all failure paths and restart behavior on generated data in a scratch location. Safely reviewing code is separate from using the real holdout.

## Existing rehearsal and open limits

`tests/test_holdout_synthetic_contract.py` uses fake 2018–2020 prices and checks selected boundaries, cash, gate and latched risk. It is not an implementation of the real runner or one-shot mechanism. Cross-platform LightGBM reproduction, data vintage/pay dates, prior exposure and independent M4/M5 signoff are unresolved. No evaluation is authorized by this draft.
