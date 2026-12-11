# ETF Momentum with a Volatility State Gate

> **Final project working material (2 December):** See [current team assignments, exploratory 20-ETF work, and limitations](docs/final_project/README.md). The midterm 5-ETF instructions and results below remain historical; the revised adaptive-risk/ML system and independent final validation are not yet complete.

## Final project: rebuild the 20-ETF development data (from the repo root)

**Status (8 December 2026):** the 20-ETF snapshot below is a development candidate, not yet frozen; the one-command final pipeline and headline table are still being written by M1 (task M1-03 in `docs/ML4T_Phan_cong_v4.xlsx`). The 2024–2025 holdout is locked. Data stay outside Git (`outputs/`, Yahoo terms).

```bash
python -m venv .venv
```
Activate it (`.venv\Scripts\activate` on Windows, `source .venv/bin/activate` on macOS/Linux), then:
```bash
python -m pip install -r requirements.txt
python experiments/final_20261202/download_audit.py
python experiments/final_20261202/probe_replacements.py
python experiments/final_20261202/probe_replacements_round2.py
python experiments/final_20261202/stage_backup_candidate.py
python experiments/final_20261202/create_qqq_corrected_snapshot.py
python experiments/final_20261202/build_verified_paydates.py
python -m unittest discover -s experiments/final_20261202
```

1. **Download (2006-01-01 to 2023-12-29 only).** The first three scripts download the 20 original tickers and the backups into `outputs/m2_final_20261201/`. They drop `Adj Close`, check every XNYS session and write `access_audit.json` with hashes. They refuse to overwrite an existing download.
2. **Candidate universe.** `stage_backup_candidate.py` replaces RSP→IWB, IJR→IWN, IJK→VUG and XLF→VTV. `create_qqq_corrected_snapshot.py` adds the QQQ 2020-09-21 distribution that Yahoo misses, by editing that one row, and builds `FINAL_DEV_CANDIDATE_QQQ_CORRECTED_NOT_FROZEN/panel_corrected.parquet` and `features_monthly_corrected.parquet`.
3. **Payable dates.** `build_verified_paydates.py` builds the verified payable dates (1,255 of 1,444 events). They are used only in the sensitivity run; the primary accounting keeps all dividends restricted.
4. **Check that your data equal the team's.** Run the commands below. Every table must report `IDENTICAL_VALUES` or `EQUAL_TO_12_SIGNIFICANT_DIGITS`. Byte hashes of Parquet files differ across pandas/pyarrow versions, so compare content, not bytes. A new download can differ if Yahoo revised history; then `DIFFERENT` names the changed columns.
   ```bash
   python experiments/final_20261202/content_fingerprint.py outputs/m2_final_20261201/FINAL_DEV_CANDIDATE_QQQ_CORRECTED_NOT_FROZEN/panel_corrected.parquet outputs/m2_final_20261201/FINAL_DEV_CANDIDATE_QQQ_CORRECTED_NOT_FROZEN/features_monthly_corrected.parquet outputs/m2_final_20261201/FINAL_DEV_CANDIDATE_QQQ_CORRECTED_NOT_FROZEN/raw_development/QQQ_2006_2023.csv --output my_fingerprint.json
   python experiments/final_20261202/content_fingerprint.py --compare docs/final_project/evidence/m2_20261208/content_fingerprint_m2.json my_fingerprint.json
   ```
5. **Holdout (after the team freeze only).** `experiments/final_20261202/download_holdout_20.py` downloads 2024–2025 once. It refuses to run without a freeze record approved by M1 and M3, the tagged freeze commit, matching development hashes and an exact confirmation sentence. See `docs/final_project/m2_final_data_status_20261208.md`.

Data issues and their bias direction: `docs/final_project/m2_final_data_status_20261208.md`. Feature definitions and checks: `docs/report/section3_4_draft.md`.

## Midterm (historical, 5 ETFs)

ML4T midterm project (five team members). Each month, hold at most two of five ETFs (SPY, QQQ, IEF, TLT, GLD) chosen by a momentum rule, Ridge or LightGBM; halve exposure when SPY volatility is high. Question: do the ML models select better than the momentum rule, after costs and an honest walk-forward evaluation?

**Status (10 November 2026):** development run (validation 2013–2023) complete; the selection rule keeps the **Rule** baseline. Reproducibility of the LightGBM rows is still open (see `docs/audits/`), so there is no freeze yet. No model, metric or backtest has been evaluated on the 2024–2025 holdout (`holdout_evaluations: 0`); M2 reports an earlier price request through 2025 that displayed only 2007 rows, and later issuer distribution exposure; the extent of analyst exposure requires audit in `results/research_ledger.md`.

## Reproduce the headline table (clean machine, from the repo root)

Python 3.14. Use a fresh virtual environment so the exact versions in `requirements.txt` are installed. Git does not contain the data (Yahoo terms), so a new clone first downloads it. The commands below were run end to end on 10/11/2026 on Windows 10 from a fresh clone of `main` in a new virtual environment; total run time about 2 minutes plus installation.

```bash
python -m venv .venv
```
Activate it (`.venv\Scripts\activate` on Windows, `source .venv/bin/activate` on macOS/Linux), then:
```bash
python -m pip install -r requirements.txt
python scripts/download_development.py --init-snapshot
python scripts/check_rerun.py --csv-dir data/raw/development
python scripts/build_dataset.py
python -m pytest -q tests
python scripts/reproduce_m1.py --output results/repro_<your_name> --operator <your_name>
python scripts/compare_repro_values.py results/m1_v3 results/repro_<your_name>/run --output results/repro_<your_name>/value_comparison.json
```

1. **Data script.** `download_development.py --init-snapshot` downloads the five ETFs for 2006-01-01 to 2023-12-29 into `data/raw/development/` (it refuses if CSVs are already there and never requests a 2024 or later date). `check_rerun.py` should report `matches M2-01: True` for all five: every column the project uses (`stable_sha256`, all columns except `Adj Close`) equals the team's recorded download.
2. **Expected and harmless:** `python scripts/verify_snapshot.py` prints `DIFFERS` after a fresh download. It checks byte-identical files against the team's frozen snapshot, and a new download always differs in `Adj Close`, which Yahoo back-adjusts with every new dividend and which the project does not use. Team members who hold the frozen snapshot place it in `data/raw/development/` instead and run `verify_snapshot.py`, which must print `Snapshot verified.`
3. `build_dataset.py` builds `data/processed/panel.parquet` (NYSE calendar, total returns with dividends on the ex-date, `Adj Close` not used, cash earns 0). It prints `content sha256: 8d15a1c72ee6d72f`; the frozen snapshot gives the same value, so the model inputs are identical either way.
4. `reproduce_m1.py` runs the full pipeline (`scripts/run_m1.py`) into `results/repro_<your_name>/run/` and compares all 63 output CSVs byte for byte with the published run in `results/m1_v3/`; the headline table is `run/tables/headline.csv`. It exits 1 because of the LightGBM rows (next section). `compare_repro_values.py` then compares values with tolerances: 43 of 63 files match on 10/11/2026, and all 20 that differ are LightGBM outputs or tables containing LightGBM rows. `run_m1.py` never overwrites `results/m1_v3/` and refuses to run with uncommitted code.
5. **Results notebook.** `notebooks/07_results.ipynb` displays the published tables (`results/m1_v3/tables/`); to view a rerun, point its `TABLES` path at `results/repro_<your_name>/run/tables`. Jupyter is not in `requirements.txt`; install it with `python -m pip install notebook`, then run `python -m jupyter nbconvert --to notebook --execute notebooks/07_results.ipynb --output-dir results/repro_<your_name>` (ran without errors on 10/11/2026). Notebooks 00–07 follow the textbook's stage order and run from the repo root.

### Expected differences and why

Evidence: `results/repro_M2_cleanvenv_20261110/` (clean virtual environment with the exact `requirements.txt` versions, fresh clone, fresh download, 10/11/2026) and `results/repro_M2_windows_20261031/` (earlier test with only LightGBM and Optuna pinned). Both were run on the M2 machine with the AI assistant, so neither is an independent-person check.

| Output | Result |
|---|---|
| Fresh download vs. frozen snapshot | **Identical** panel (content hash `8d15a1c72ee6d72f`) and headline tables. A new download differs from the snapshot only in `Adj Close`, which the project does not use. |
| Rule, Ridge, benchmarks (SPY, 60/40, equal weight), Zero, historical mean | **Exact match** with M1's Mac run on 10/11/2026 (difference 0 in CAGR, Sharpe, MDD and turnover). |
| **LightGBM rows** | **Differ between environments** even with `deterministic=True`, `n_jobs=1` and fixed seeds. `LightGBM_kill` net Sharpe: 0.648 on M1's Mac (reference), **0.268 on Windows with the exact `requirements.txt` versions (10/11/2026)**, 0.268 on the Linux rerun for M4, and 0.724 on the earlier Windows test with other NumPy/pandas/scikit-learn versions. Windows and Linux agree when the versions match, which points at the Mac environment or the library versions rather than the operating system alone, but **the cause is not established**. |
| **Model selection** | **Unchanged** in every run: the paired IC lower bound of LightGBM vs. Rule stays negative (Mac −0.128, Windows exact versions −0.129, earlier Windows −0.131), so the Rule is kept. |

Other possible sources of differences: Yahoo revising history after 10/11/2026 (detected by `check_rerun.py` through `stable_sha256`), and library versions other than those in `requirements.txt`. macOS LightGBM may need an OpenMP runtime from the package manager.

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

- **Frozen snapshot.** The team's model runs use five CSVs whose hashes are in `results/m1_v3/receipt.json` and `results/data_quality/audit_20261028/01_input_manifest.json`; `python scripts/verify_snapshot.py` checks them. The snapshot is shared inside the team, not through Git (Yahoo terms). A fresh download cannot match it byte for byte because Yahoo back-adjusts `Adj Close` with every new dividend, and may differ in model inputs. The M2 checks on 31 October and 10 November 2026 matched the usable inputs (identical panel content hash); future downloads must be verified separately with `check_rerun.py`.
- **Later downloads** without `--init-snapshot` go to `data/raw/downloads/<UTC time>/` and never touch the snapshot; `check_rerun.py` compares them with the fixed records. The records `five_development_access.json` (original Mac download) and `windows_rerun.json` (28/10/2026) are never overwritten; each run writes its own file in `results/data_quality/reruns/`.
- **Known vendor errors** (`results/data_quality/distributions/README.md`): Yahoo misses two distributions (QQQ 2020-09-21, TLT 2012-11-01), understating one day's total return by ≤ 0.22%. Kept as is and disclosed.

## Limitations

Fixed five-ETF menu chosen with hindsight (point-in-time universe = FAIL, disclosed); no historical data vintages; dividends withheld from buying power in the cash engine (payable dates now available in `results/data_quality/distributions/pay_dates.csv`); the kill-switch ladder is latched (no reset), which halves exposure from 2015 onwards in the `_kill` variants. Model selection is an operational rule, not a significance claim. Independent reruns by team members other than M1 and the freeze are still required before the single holdout evaluation.

## Final report and post-observation diagnostics

The updated 11 December report and 12-slide deck are in [`deliverables/final_20261211/`](deliverables/final_20261211/). The additional non-ML baselines, reconstructed monthly IC, cost simulations, methodology and limitations are in [`docs/final_project/posthoc_diagnostics_20261211.md`](docs/final_project/posthoc_diagnostics_20261211.md); the partial trial inventory is in [`docs/final_project/trial_inventory_limitations_20261211.md`](docs/final_project/trial_inventory_limitations_20261211.md). The 2024–2025 sample was already observed and these additional analyses are post-hoc, not a sealed holdout. Data vintage, DSR and independent cross-platform verification remain open.

The later [`deliverables/final_audited_20261211/`](deliverables/final_audited_20261211/) revision adds the [DSR sensitivity, data-timing checks and Windows inference audit](docs/final_project/dsr_pit_windows_audit_20261211.md). The Windows comparison is limited to fixed feature vectors and trained models; it does not establish full end-to-end reproducibility or point-in-time source data.
