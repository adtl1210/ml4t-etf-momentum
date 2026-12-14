# Candidate 2026 rebuild: draft, not a completed evaluation

All decisions, past tests and the three previously exposed SPY dividend values remain in the research ledger. The user reports personally not viewing 2026 prices, returns or strategy performance. A prospective freeze before viewing test results does not turn a historical period into a live experiment, and does not establish PIT source vintages or erase earlier selection.

- `prepare_candidate.py`: fits the previously selected fixed LightGBM specification using the already observed 2006–2025 data. It rejects inputs beyond 31 December 2025.
- `signal_candidate.py`: builds month-end features and fixed-model / rule targets for the **proposed** January–November 2026 period. Data are supplied by the caller.
- `real_candidate_runner.py`: a prototype 2026 downloader and four-account evaluator with model/protocol/data hashes, clean tagged checkout and an exclusive local pre-fetch reservation. This is a local guard, not tamper-proof enforcement across machines or directories. It stops on missing sessions or nonzero split events; it does not prove price, volume or dividend basis or PIT source availability.
- `synthetic_runner.py` and `test_*.py`: rehearsals use invented bars. A synthetic flag is a caller assertion, not provenance verification.

The previous fixed-model strategy, cost and risk decisions are candidates; the 2026 period, prior dividend exposure, short sample and other participant/tool exposure require honest disclosure and instructor assessment. The current YAML is **DRAFT**, not a freeze. Do not run `real_candidate_runner.py` on 2026 data until sources and assumptions have been reviewed, a freeze is recorded and the exposed data issue has been addressed. A failed or interrupted reserved attempt is documented; do not delete the reservation or silently rerun.

Run the synthetic suite in the documented Python environment:

```bash
python -m unittest discover -s experiments/holdout_rebuild_20261214 -p 'test_*.py' -v
```

The 2026 candidate model is a post-observation development fit, not a guarantee of an independent or investable strategy. The full DSR trial history and source-vintage verification remain unresolved. The prototype includes signal IC and block-bootstrap Sharpe intervals, tested only on invented data. Cost sweeps, a complete research-ledger DSR, verified PIT, and independently demonstrated data-to-headline reproduction remain incomplete.
