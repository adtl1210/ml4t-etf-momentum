# Final project: development-only research scripts

**Status: exploratory prototype; not the final dynamic-risk model, not a frozen protocol, not production trading, not holdout.** Outputs and raw data are intentionally excluded from Git; `outputs/` is ignored. The historical 5-ETF midterm remains under the existing `src/`, `scripts/`, and `results/m1_v3/` paths. The scripts here do not overwrite those outputs.

## What is present

- `download_audit.py`: obtains the originally proposed 20 ETFs, only dates from 2006-01-01 to 2023-12-29, drops `Adj Close`, and writes row checks and a receipt. `probe_replacements.py` and `probe_replacements_round2.py` fetch the four approved-for-exploration replacements (IWB, IWN, VUG, VTV). The vendor can revise prior history, so new downloads may differ.
- `stage_backup_candidate.py`: stages the retrospective 20-ETF proposal; not a PIT or corporate-action certification.
- `create_qqq_corrected_snapshot.py`: makes an additive versioned snapshot correcting the QQQ 2020-09-21 dividend using the already-recorded Nasdaq source in `results/data_quality/distributions/source_QQQ.csv`; preserves the original. Since 4 December 2026 it edits that one row as text, so the corrected file is the raw file plus one changed line and its hash (`50432b…`) no longer depends on the pandas version; earlier runs rewrote the whole CSV and changed float digits in other rows (M1's `cb39ae…`, values equal within 6e-14).
- `build_diagnostic.py` / `training_diagnostics.py`: daily panel and exploratory 20-feature diagnostics; the breadth feature is **all available 20**, not the final eligibility-based feature. They do not generate final labels.
- `build_verified_paydates.py`: builds the conservative partial pay-date mapping from M2's 20-ETF issuer/exchange reconciliation (`docs/final_project/evidence/m2_20261204/pay_dates_20.csv`). 1,255 of 1,444 candidate events are released on their verified payable date; the other 189 (VTV, VUG, QQQ before June 2012, amount differences, payments in January 2024, one State Street row with payable before record date) stay restricted. The earlier version covered 115 events (SPY and QQQ only).
- `rule20_corrected_restricted.py`: exploratory development Rule, SPY and equal-weight benchmarks with all dividends restricted. This is not Ridge/LightGBM or the proposed adaptive risk. `rule20_partial_paydates.py` is a separate sensitivity; its uneven verified pay-date coverage materially limits comparisons. `rule20_diagnostic.py` preserves the earlier uncorrected version.
- `paydate_engine/`: isolated experimental copy of midterm engine with partial-pay-date ledger; it does not replace `src/etfmom/backtest.py`. `compare_rule20_runs.py`: 13-file byte/value comparison, diagnostic only.

## Reproduce the development diagnostic in a fresh clone

Python and dependencies: see repository `requirements.txt`. Use a new virtual environment. The following steps download development-only market data; provider access and data usage terms apply. **Windows and independent-person execution of this new workflow has not been confirmed.** A same-operator Mac replay on 2 December reproduced all 13 development CSVs byte-for-byte using the previously downloaded identical snapshot, not a fresh vendor download.

```bash
python -m pip install -r requirements.txt
python experiments/final_20261202/download_audit.py
python experiments/final_20261202/probe_replacements.py
python experiments/final_20261202/probe_replacements_round2.py
python experiments/final_20261202/stage_backup_candidate.py
python experiments/final_20261202/create_qqq_corrected_snapshot.py
python experiments/final_20261202/build_verified_paydates.py
python -m unittest discover -s experiments/final_20261202 -v
python -m unittest discover -s experiments/final_risk_prototype -v
python -m unittest discover -s experiments/repro_fingerprint -v
python experiments/final_20261202/rule20_corrected_restricted.py
python experiments/final_20261202/verify_corrected_restricted.py
python experiments/final_20261202/rule20_partial_paydates.py
python experiments/final_20261202/verify_partial_paydates.py
```

Scripts intentionally refuse to overwrite existing snapshots or runs. A rerun must use a fresh clone/workspace or explicitly preserve and rename the old **local** output before rerunning; do not overwrite references. No step requires or should request 2024–2025 prices. Before running, record actual timestamp, commit, environment and input hashes; prior development results were already seen. A fresh download may differ from the 1 December snapshot, so compare content/hashes rather than silently assuming equivalence.

To compare with the coordinator's authorized copy of a reference output directory:

```bash
python experiments/final_20261202/compare_rule20_runs.py <reference_run_directory> outputs/m2_final_20261201/RULE20_CORRECTED_RESTRICTED_MAIN --output outputs/m2_final_20261201/your_comparison.json
```

The reference directory must contain exactly the 13 account/decision CSVs; compare is row-order sensitive and rejects 2024+ dates in date columns. It reports both hashes and numeric tolerance matches; tolerance results are diagnostic, not formal approval. Paths in this command are placeholders; obtain a correctly authorized development-only reference. `outputs/` stays outside Git to avoid accidental data publication.
