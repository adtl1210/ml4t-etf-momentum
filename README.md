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

Create a project virtual environment, install requirements-data.txt, then run `python scripts/download_development.py` from the root. The source probe ran on the Mac using a pre-existing environment; a Windows rerun on 28/10/2026 matched rows, dates and dividend counts (results/data_quality/windows_rerun.json). The script writes only development data, caches and quality manifests.

Reruns never overwrite the fixed records `five_development_access.json` (original Mac download) or `windows_rerun.json` (M2-01). Each run of `download_development.py` and `check_rerun.py` writes its own timestamped file under `results/data_quality/reruns/`; commit that file as your reproduction evidence and compare `stable_sha256` (Adj Close is excluded because Yahoo back-adjusts it with every new dividend).

This is the new ETF workspace. The prior Vietnam prototype remains separate under vietnam-ml-trading. Its costs, taxes and settlement rules must not be copied into a US ETF account without a new contract.
