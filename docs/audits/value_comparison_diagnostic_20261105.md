# Development reproduction value comparison diagnostic

The original 63-file byte comparison and its exit code remain unchanged. `scripts/compare_repro_values.py` is a **diagnostic** for identifying numerical, decision, or ordering differences; it does not certify reproducibility, independent operation, input provenance, data vintage or readiness for holdout. The value thresholds discussed with the team are proposals until documented in the decision ledger for a future run. The previous M4 rerun remains NOT PASS.

From the repository root after a development replay:

```bash
python scripts/compare_repro_values.py results/m1_v3 results/repro_M4_run03/run --output results/repro_M4_run03/value_diagnostic.json
```

It requires exactly 63 reference CSVs after the same three supplementary files are excluded as in `reproduce_m1.py`; reports missing actual files, schema or row-order mismatch, byte hashes, and the first differing cell in each file. Empty files and identical bytes are handled. Row order is deliberately strict; a reordered but otherwise equivalent result needs manual investigation. It compares numeric trade shares and risk stages exactly, and compares ticker/side/date text exactly. Target-weight JSON is parsed, requiring the same symbols and numerically equal weights.

For diagnosis it uses absolute `1e-8` and relative `1e-12` for generic numeric values, USD absolute `0.01` for money columns, and absolute `1e-6` for CAGR, Sharpe and MDD. It does not check uniqueness of keys, independently rehash input snapshots, validate calendar/PIT correctness, or inspect reference-run process/independence. Exit 0 means only that these 63 diagnostic value comparisons matched. Separate controls and team review are required.

## Historical M4 run02, analyzed after the event

Using the submitted run02 files: 12/63 byte matches and 43/63 value matches. Twenty files still differ on these diagnostic criteria, including LightGBM predictions, target selection, trades, NAV, search, inference and downstream tables. This is not a new independent run, not a retroactive PASS, and not an acceptance of tolerances chosen after reviewing historical results. The 20 failing files and first differences are in `m4_run02_diagnostic.json` in the M1 delivery bundle.

Self-comparison produced 63/63 for both checks. Three targeted tests cover discrete decisions, tolerance/weights, and empty/missing/row-count cases; the complete repository suite passed 30 tests on the M1 Mac with its local OpenMP workaround. M4/M5 still need to run from a fresh clone with the agreed inputs and environment, record actual commands and exit codes, and review all material differences before any freeze.
