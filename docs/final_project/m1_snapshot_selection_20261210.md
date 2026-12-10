# Development snapshot selection — 10 December 2026

**Status: user-selected M1 development candidate; not a protocol freeze or holdout authorization.**

The coordinator reported that the M2 Windows panel and feature files are unavailable and authorized proceeding with a single source whose lineage and limitations are recorded. The selected source is M1's Yahoo development snapshot, covering 20 US equity ETFs from 3 January 2006 through 29 December 2023, with one explicit Nasdaq-sourced QQQ distribution correction on 21 September 2020. It is the same snapshot used by the recorded LightGBM development and year-end candidate runs.

The M2 proposed reconciliation rule would have stopped if rounded-12 content hashes differed. They do differ for three panel columns and 16 feature columns. The present decision is an explicit, later **change of approach**: use one identifiable M1 snapshot while disclosing the unresolved differences. It does not retroactively make the fingerprints pass, prove equivalence, remove the issue from the record, or waive any remaining holdout gate.

The manifest records the SHA-256 of 20 source CSVs, both derived Parquet files, two source receipts, the feature builder and the cited QQQ evidence. `verify_selected_m1_snapshot.py` verifies these hashes, uses no network, refuses 2024+ dates and recomputes the panel and monthly features. On one Mac, the 20 source hashes and both output hashes matched; rebuilding yielded exactly equal values for 90,580 panel rows and 4,320 monthly-feature rows. The test is reproducible on this operator's environment only; it does not establish another platform's output equivalence.

For an extracted local archive, run from a checkout containing this verifier and the original feature builder and QQQ evidence:

```bash
python experiments/final_20261202/verify_selected_m1_snapshot.py \
  --snapshot <extracted-snapshot-directory> \
  --manifest <extracted-snapshot-directory>/m1_selected_snapshot_manifest_20261210.json \
  --report <new-report-path>.json
```

The report path must not already exist. Python, pandas, NumPy, Parquet support and `exchange_calendars` are required. Exact-value rebuilds may fail on another environment; report the failure rather than changing the manifest or original files. The local archive was extracted to a separate directory and passed this same-machine check. The raw data and Parquet files are not part of this GitHub evidence commit.

Known limitations: Yahoo files are a present-day historical snapshot, not certified historical vintages; the universe was selected retrospectively; price/share units and distribution completeness are not fully verified; one QQQ distribution was corrected with the recorded Nasdaq source; 189 M2 distribution events lack verified payable dates; the primary account holds all dividend claims outside buying power. Windows M2 panel/features were unavailable for direct numeric comparison; 12-digit fingerprints do not match. These limitations can affect measured performance and do not have a universally proven direction.

The user's proposed annual LightGBM refit remains a separate draft policy: fixed model hyperparameters and risk candidate C, a refit at each specified year boundary using completed labels, and a continuous account. Neither this data selection nor the draft policy opens holdout. A reviewed real-data runner, source/action/settlement handling, reproducibility qualification, truthful exposure record and final executable freeze remain required.
