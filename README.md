# ETF Momentum with a Volatility State Gate

Practical ML4T project for five team members. Data feasibility and design stage; no ETF models/backtests or holdout evaluation yet.

## Confirmed scope

- Candidate ETFs: SPY, QQQ, IEF, TLT, GLD. Fixed selected menu, not a historical all-ETF universe.
- Maximum rebalance target 50% per selected ETF; one eligible ETF leaves 50% cash, no eligible ETFs leaves 100% cash. High-volatility gating halves those targets; market drift is reported separately.
- Monthly rebalancing; Rule/Ridge/LightGBM comparison to follow. Rule baseline selects at most two ETFs with positive momentum.
- Volatility gate: halve invested exposure in a high-volatility state; precise estimator and threshold still to be frozen.
- Development 2006–2023; holdout 2024–2025, not downloaded or evaluated by these scripts.
- Free sources only. Internal completion 31 October; presentation 11 November. Calendar year follows the 2026 course context.

## Verified access

Fresh yfinance 1.4.0 requests succeeded for all five ETFs: 4,529 rows each, 2006-01-03 through 2023-12-29. No invalid OHLCV rows, duplicate dates or zero volumes in these checks. OHLC, Adj Close, Volume and distribution/split columns are present. This establishes access and row consistency, not full raw/PIT or trading certification. No reported development splits does not establish absence of later restatements.

The raw provider snapshots remain in local work storage and are excluded from the starter package. Use results/data_quality/five_development_access.json for checksums and source parameters. Prices may be revised on download.

## Start here

- docs/TEAM_ASSIGNMENTS_AND_MILESTONES_EN.md
- docs/GITHUB_GETTING_STARTED_VI.md
- docs/DECISIONS_AND_OPEN_ITEMS_EN.md

Create a project virtual environment, install requirements-data.txt, then run `python scripts/download_development.py` from the root. The source probe ran on the Mac using a pre-existing environment; a clean Windows run is UNTESTED. Model dependencies and training/portfolio code are not yet added. The script writes only development data, caches and quality manifests.

This is the new ETF workspace. The prior Vietnam prototype remains separate under vietnam-ml-trading. Its costs, taxes and settlement rules must not be copied into a US ETF account without a new contract.

## M1 revised development entry point (30 October 2026)

The official revised development contract is `setup.yaml` (v3, merged on M2 commit f80bbfe). It is not a holdout freeze. Earlier21-session tests are retained as non-collected reference files under tests/legacy. Monthly label/cash0/arithmetical-volatility/training-frozen-gate tests replace them.

```bash
python -m pip install -r requirements.txt
python scripts/build_dataset.py
python -m pytest -q tests
python scripts/make_folds.py
python scripts/run_m1.py
```

The five development CSVs are required under data/raw/development and are not distributed through Git. Reuse the frozen input snapshot and match hashes; a later Yahoo download may differ. IRX and archive targets are not read. All model results go to results/m1_v3, with logs appended to results/run_log.csv. The runner refuses dirty code/protocol and refuses overwriting an existing results directory. For a deliberate repeat use --output with a new directory and record why. A repeat is not an independent-person verification.

macOS LightGBM may require an OpenMP runtime supplied by the user's package manager. This machine used an existing local runtime; its absolute path is not a portable project requirement. Clean macOS/Windows installation remains a separate verification gate.

Remaining limitations: fixed survivor menu; raw/split vintage; verified payable dates absent, so dividend claims are restricted from buying power in the cash engine. Conditional model selection is not an assertion of statistical significance. M3 ledger review and M4/M5 independent reruns are required before freeze/holdout. No script here downloads holdout.
