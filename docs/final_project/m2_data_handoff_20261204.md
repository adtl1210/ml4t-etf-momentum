# M2 data and feature handoff — 4 December 2026

**Status:** development-only review of the 20-ETF candidate snapshot and its 20 diagnostic features. Not a frozen protocol, not PIT certification, no labels, model outcomes or holdout. **Operator:** M2's Windows machine, prepared with an AI assistant; the snapshot steps reuse M1's scripts, so this is an independent re-download and review, not an independent code base.

Evidence: `docs/final_project/evidence/m2_20261204/`. Scripts: `experiments/final_20261202/m2_feature_review.py`, `m2_distributions_20.py`. Market data stay outside Git (`outputs/`).

## 1. Independent re-download: 24 of 24 files byte-identical

On 4 December 2026, the README steps in `experiments/final_20261202/` were run on Windows 10 x64 (Python 3.14.6, pandas 3.1.2, NumPy 2.5.5, yfinance 1.4.0, exchange_calendars 4.13.2). Every raw CSV matches M1's Mac download of 1 December byte for byte: the 20 original tickers and the 4 backups IWB, IWN, VTV, VUG (`hash_comparison_with_m1.txt`). Each has 4,529 XNYS sessions, 2006-01-03 to 2023-12-29, with no missing or extra sessions and the same dividend counts. M1's receipts also list IWS, IWP, VTI, VBR and IWW, which the current scripts no longer download, so they were not rechecked.

Agreement shows that Yahoo served the same history three days apart on two platforms. It does not show that the history is correct or point-in-time.

## 2. Candidate universe and corporate actions

The staged candidate is SPY, QQQ, IWM, IWD, IWF, IWB, MDY, IWN, IJH, VUG, IYR, XLE, VTV, XLK, XLV, XLI, XLP, XLU, XLY, XLB. It contains **no vendor split records** in 2006–2023; RSP, IJR, IJK and XLF, which do, were replaced.

**New finding: five funds are back-adjusted for a later split.** For XLB, XLE, XLK, XLU and XLY, State Street's per-share distributions are almost exactly twice Yahoo's on matched ex-dates (median ratio 1.999–2.001). The plain reading is a 2-for-1 split after 2023 that Yahoo applied backwards to 2006–2023 prices, volumes and dividends. Returns are unaffected, because every field is scaled together, and close × volume is unchanged. Price and share-volume levels, however, are not those that traded, and the snapshot carries post-2023 information. The factor is inferred from dividend ratios, not from an issuer notice; M1/M3 should decide whether to confirm it and record the exposure.

## 3. QQQ correction and derived files

The corrected QQQ file differs from Yahoo's in exactly one row: 2020-09-21, Dividends 0.0 → 0.38824. Its SHA-256 still differs from M1's corrected file (`50432b…` vs `cb39ae…`), although both start from byte-identical raw files. M1's file must differ elsewhere; M1 should diff the two files. The panel and feature Parquet files also differ in file hash, which is expected across pandas/pyarrow versions. Content hashes for comparison are in `feature_review.json` (panel `18bcdf1d…`, monthly features `0753c96d…`); M1 should report the same content hash.

## 4. Feature dictionary and checks

All 20 features use daily total returns (dividends on the ex-date) known at the close of decision date t, sampled at month-ends. All are complete for 20 ETFs from 2007-02-28 (4,060 rows), with no non-finite values.

| Feature | Definition | Role | First value |
|---|---|---|---|
| mom_21, mom_63, mom_126 | Total return over 21 / 63 / 126 sessions | Signal | 2006-02 to 2006-07 |
| mom_252_skip21 | Return from t−252 to t−21 (12-1 momentum) | Signal | 2007-01 |
| mom_252_full | Return over 252 sessions (time-series momentum) | Signal | 2007-01 |
| mom_126_vol | mom_126 ÷ rvol_63 | Signal | 2006-07 |
| rev_5 | −(5-session return) | Signal | 2006-01 |
| dist_ma200 | Total-return index ÷ its 200-session mean − 1 | Signal | 2006-10 |
| rel_mom_spy_63 | mom_63 minus SPY's mom_63 (always 0 for SPY) | Signal | 2006-04 |
| cs_rank_mom_126 | Cross-sectional percentile of mom_126 among the 20 | Signal | 2006-07 |
| rvol_21, rvol_63, rvol_126 | Annualised std of daily returns | State | 2006-02 to 2006-07 |
| rvol_ratio_21_63 | rvol_21 ÷ rvol_63 | State | 2006-04 |
| downside_63 | Annualised root mean square of negative daily returns | State | 2006-04 |
| mdd_63 | Index ÷ its 63-session high − 1 | State | 2006-04 |
| beta_spy_126 | Rolling beta to SPY (always 1 for SPY) | State | 2006-07 |
| corr_spy_iwm_63 | SPY–IWM return correlation, same for all ETFs | Market state | 2006-04 |
| spy_rvol_pct | Expanding percentile of SPY rvol_21, same for all ETFs | Market state | 2007-02 |
| market_breadth_ma200_all20 | Share of the 20 ETFs above their 200-session mean, same for all ETFs | Market state | 2006-10 |

Checks run:

- **No future input:** features recomputed on panels truncated at 2010-06-30, 2016-03-31 and 2019-12-31 equal the full-panel values within 1e-12 (cut-offs differ from M1's 2013 and 2020 checks).
- **Breadth by hand:** 0.00 on 2008-10-31, 0.05 on 2015-08-31 and 1.00 on 2021-06-30, equal to the pipeline.
- **Redundancy (first training window, descriptive):** |ρ| ≥ 0.9 for rvol_63–downside_63 (0.99), mom_252_skip21–mom_252_full (0.97), mom_126–dist_ma200 (0.95), rvol_63–rvol_126 (0.91), mom_126–mom_126_vol (0.91). Nothing was removed.

Limits: breadth is computed over this retrospective 20-ETF menu, so it changes if the menu changes and inherits its hindsight. The three market-state features cannot rank ETFs on their own. SPY's `rel_mom_spy_63` and `beta_spy_126` are constants.

## 5. Distributions and payable dates: 1,259 of 1,444 verified

Each vendor distribution was compared with State Street (SPY, MDY, XL\*), iShares (IWM, IWD, IWF, IWB, IWN, IJH, IYR) and Nasdaq (QQQ from June 2012). Sources were parsed in memory, filtered to ex-dates before 2024, and their SHA-256 recorded (`summary_20.json`). `pay_dates_20.csv` lists the **1,259 matched events with record and payable dates**, up from 115 before. Three December 2023 events pay in January 2024; those are payment dates for development dividends, not holdout prices.

| Status | Events | Detail |
|---|---|---|
| Match within USD 0.001 | 1,259 | After the inferred ×2 unit factor for XLB, XLE, XLK, XLU, XLY |
| No free source | 171 | VTV, VUG (144); QQQ before June 2012 (27) |
| Amount differs | 11 | All eight XL\* funds on 2006-09-15, IJH 2006-06-23, SPY 2021-12-17 (−USD 0.0034), XLP 2009-12-18 |
| Vendor only / source only | 3 / 3 | MDY 2020-03-20 in Yahoo but not State Street, MDY 2021-06-18 the reverse; QQQ 2012-09-21 and 2012-12-21 absent from Nasdaq; two zero-amount XLK rows |

Median days from ex-date to payment: 6 for iShares funds, 10 for Select Sector SPDRs, 39–42 for SPY, MDY and QQQ. No payment date was invented. Events without a verified date stay restricted, as the coordinator chose.

## 6. Earlier Windows runs (31 October and 10 November)

The full working copies are gone: Windows cleared the temporary folders, leaving only empty directories, Git packs and two DLLs. What survives is in Git: `results/repro_M2_windows_20261031/` and `results/repro_M2_cleanvenv_20261110/` (comparison, environment, headline, paired IC, signal summary, value comparison). Intermediate files such as `inner_search.csv` and `predictions.csv` from those runs cannot be recovered; a new Windows run with M1's fingerprint helper would regenerate them.

## 7. Open questions for M1

1. Accept the five back-adjusted funds and record their post-2023 split as a disclosed exposure, or replace them?
2. Diff the corrected QQQ file; why does its hash differ?
3. Use the 1,259 verified payable dates for a partial release, keeping the 185 others restricted?
4. Keep VTV and VUG with no independent distribution source?
5. Breadth eligibility: all 20 candidates, or only liquidity-eligible ETFs at each date?
