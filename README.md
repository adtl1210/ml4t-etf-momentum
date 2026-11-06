# ETF Momentum with a Volatility State Gate

ML4T midterm project (five team members). Each month, hold at most two of five ETFs (SPY, QQQ, IEF, TLT, GLD) chosen by a momentum rule, Ridge or LightGBM; halve exposure when SPY volatility is high. Question: do the ML models select better than the momentum rule, after costs and an honest walk-forward evaluation?

**Status (5 November 2026):** development run (validation 2013–2023) complete; the selection rule keeps the **Rule** baseline. Reproducibility of the LightGBM rows is still open (see `docs/audits/`), so there is no freeze yet. No model, metric or backtest has been evaluated on the 2024–2025 holdout (`holdout_evaluations: 0`); M2 reports an earlier price request through 2025 that displayed only 2007 rows, and later issuer distribution exposure; the extent of analyst exposure requires audit in `results/research_ledger.md`.

## Reproduce the headline table (clean machine, from the repo root)

Python 3.14 was used (Mac arm64 by M1, Windows 10 x64 for the M2 test). M1's reference run used the exact versions in `requirements.txt`.

```bash
python -m pip install -r requirements.txt
python scripts/verify_snapshot.py
python scripts/build_dataset.py
python -m pytest -q tests
python scripts/reproduce_m1.py --output results/repro_<your_name> --operator <your_name>
```

1. Place the team's five frozen development CSVs in `data/raw/development/` and verify their hashes before building. A fresh Yahoo download is a separate source check; do not assume it is the same snapshot. No holdout date is requested.
2. `build_dataset.py` builds `data/processed/panel.parquet` (NYSE calendar, total returns with dividends on the ex-date, `Adj Close` not used, cash earns 0).
3. `reproduce_m1.py` runs the full pipeline (`scripts/run_m1.py`) into `results/repro_<your_name>/run/` and compares all 63 output CSVs with the published run in `results/m1_v3/`; the headline table is `tables/headline.csv`. `run_m1.py` never overwrites `results/m1_v3/` and refuses to run with uncommitted code. It takes about half a minute.
4. `notebooks/07_results.ipynb` displays the published tables (`results/m1_v3/tables/`); to view a rerun, point its `TABLES` path at `results/repro_<your_name>/run/tables`. Notebooks 00–07 follow the textbook's stage order and run from the repo root (all executed without errors on Windows, 31/10/2026).

### Expected differences and why

Tested on 31/10/2026 on the M2 machine from a fresh clone (`results/repro_M2_windows_20261031/`), once with a fresh Yahoo download and once with the team's frozen snapshot. This is not an independent-person check, and the strict 63-file comparison exits 1 because of byte-level differences and the LightGBM rows:

| Output | Result |
|---|---|
| Fresh download vs. frozen snapshot | **Identical** headline tables (max difference 0.0). A new download differs from the snapshot only in `Adj Close`, which the project does not use. |
| Rule, Ridge, benchmarks (SPY, 60/40, equal weight), monthly dataset | Match M1's Mac run (differences ≤ 1e-5, floating point). |
| **LightGBM rows** | **Differ between environments** even with `deterministic=True`, `n_jobs=1` and fixed seeds: `LightGBM_kill` net Sharpe is 0.648 (M1 Mac reference), 0.724 (M2 Windows test) and 0.268 (Linux rerun for M4). **The cause is not established:** these runs differ in operating system, architecture and some library versions (the Windows test pinned only LightGBM and Optuna; it used NumPy 2.4.6, pandas 3.0.3, scikit-learn 1.9.0). |
| **Model selection** | **Unchanged** in the Mac and Windows runs: the paired IC lower bound of LightGBM vs. Rule is negative (Mac −0.128, Windows −0.131), so the Rule is kept. |

Other possible sources of differences: Yahoo revising history after 31/10/2026 (checked with `scripts/check_rerun.py`, which compares a new download with the recorded `stable_sha256`), and library versions other than those in `requirements.txt`. macOS LightGBM may need an OpenMP runtime from the package manager.

## Repository map

| Path | Content |
|---|---|
| `setup.yaml` | Trading setup and evaluation protocol (v3, monthly) |
| `scripts/` | Data download and checks, dataset build, folds, model runner (`run_m1.py`), reproduction (`reproduce_m1.py`), distribution reconciliation. `download_holdout.py` refuses access until the freeze. |
| `src/etfmom/` | Features, labels, walk-forward splits, models, cash engine, volatility gate, kill-switch, costs, metrics, inference, ledger |
| `notebooks/00`–`07` | 00 download · 01 setup · 02 data quality/PIT · 03 labels and features · 04 triage · 05 models · 06 costs, benchmarks, risk · 07 results |
| `results/m1_v3/` | Published development run (tables, account simulations, receipt with input hashes) |
| `results/run_log.csv`, `results/research_ledger.md` | Run log (one row per run) and narrative ledger |
| `results/data_quality/` | Access records, M1's audit, distribution reconciliation against issuers |
| `docs/` | Section 1, monitoring plan, risk matrix, team plan and status |

## Data notes

- **Frozen snapshot.** The team's model runs use five CSVs whose hashes are in `results/m1_v3/receipt.json` and `results/data_quality/audit_20261028/01_input_manifest.json`; `python scripts/verify_snapshot.py` checks them. The snapshot is shared inside the team, not through Git (Yahoo terms). A fresh download cannot match it byte for byte because Yahoo back-adjusts `Adj Close` with every new dividend, and may differ in model inputs. The 31 October M2 check matched the usable inputs then; future downloads must be verified separately.
- **Later downloads** without `--init-snapshot` go to `data/raw/downloads/<UTC time>/` and never touch the snapshot; `check_rerun.py` compares them with the fixed records. The records `five_development_access.json` (original Mac download) and `windows_rerun.json` (28/10/2026) are never overwritten; each run writes its own file in `results/data_quality/reruns/`.
- **Known vendor errors** (`results/data_quality/distributions/README.md`): Yahoo misses two distributions (QQQ 2020-09-21, TLT 2012-11-01), understating one day's total return by ≤ 0.22%. Kept as is and disclosed.

## Limitations

Fixed five-ETF menu chosen with hindsight (point-in-time universe = FAIL, disclosed); no historical data vintages; dividends withheld from buying power in the cash engine (payable dates now available in `results/data_quality/distributions/pay_dates.csv`); the kill-switch ladder is latched (no reset), which halves exposure from 2015 onwards in the `_kill` variants. Model selection is an operational rule, not a significance claim. Independent reruns by team members other than M1 and the freeze are still required before the single holdout evaluation.
