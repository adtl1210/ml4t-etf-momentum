# M2 Final-Project Data and Feature Audit

**Date:** 1 December 2026  
**Status:** exploratory development-only diagnostic; **not approved for backtesting, modeling or holdout evaluation**.  
**Presentation date reported by coordinator:** 8 December 2026.  
**Operator:** M1/coordinator with AI assistance, acting on M2 tasks; **not an independent M2/M4/M5 run**.  
**Code baseline for project context:** `2430f8f84f53b843fb2b156d26afc866607bd73f`; the new 20-ticker scripts and files are local, not integrated or committed to this baseline.

## Data acquired

Requested 2006-01-01 through 2023-12-31 inclusive (`end=2024-01-01` exclusive) from Yahoo via yfinance 1.4.0, `auto_adjust=False`, `actions=True`, `repair=False`. The `Adj Close` column was removed before files were saved and was not used as a feature. This exclusion does **not** establish that the other vendor fields have untouched historical vintages. No price request for 2024–2025, holdout evaluation, model training or strategy backtest was performed.

All 20 candidate tickers returned 4,529 rows matching the XNYS sessions from 2006-01-03 through 2023-12-29. Initial checks found zero missing or extra sessions, duplicate dates, invalid OHLCV rows or zero-volume days. These checks assess the returned rows and calendar, not whether values, historical volumes or corporate actions are objectively correct.

Ticker groups: SPY QQQ IWM IWD IWF RSP MDY IJR IJH IJK IYR XLE XLF XLK XLV XLI XLP XLU XLY XLB. The list is retrospective and survivors-only; an entirely PIT universe cannot be claimed. Issuer launch/listing dates were not independently verified here for every candidate. Successful historical retrieval is not proof of actual past listing or freely reproducible vintage.

## Corporate actions: unresolved acceptance blocker

The Yahoo response includes action records:

| ETF | Date | Vendor split field |
|---|---|---:|
| RSP | 2006-04-27 | 4.0 |
| IJR | 2017-01-19 | 2.0 |
| IJK | 2020-10-19 | 4.0 |
| XLF | 2016-09-19 | 1.231 |

These are **vendor records, not issuer-verified facts or instructions to apply a split**. Nearby reported price levels look continuous in these four cases; continuity does not prove price, dividend, volume, share-count or cash accounting is correct. XLF requires special scrutiny. The old development builder intentionally refuses any split event; its assumption that vendor OHLC can simply be used is not certified for these new names. Do not trade/backtest/declare the 20-ticker dataset accepted until M1/M2 review source conventions and execution accounting or agree and document a defensible restricted scope. No ticker was silently removed or replaced.

Previously reported missing QQQ distributions and historical price/split vintage limitations remain unresolved. Corporate actions/payable dates and dividend spendability require further investigation. No paid source or guessed cash dates were introduced.

## Inputs vs prior 5-ETF snapshot

For SPY and QQQ, dates and values of Open, High, Low, Close, Volume, Dividends and Stock Splits matched the old local 2026-10 snapshot exactly in a pandas numeric comparison. This check does not certify independent source truth or all other files/columns and does not prove the final feature arrays match across OS. File bytes differ because layout/selected columns differ.

## Exploratory 20-feature output

The diagnostic builder emitted 90,580 symbol-session rows and 4,320 symbol-month rows, with 4,060 monthly rows finite across the 20 candidates. Initial missing values are expected from rolling/expanding warm-up, but each variable must still pass review. The receipt lists missing counts and file SHA-256. There are no labels or model outcomes.

Features retain 14 old inputs, replace SPY–TLT correlation with SPY–IWM correlation, and add five proposed inputs (252-day momentum, downside semivolatility, 126-day volatility, relative SPY momentum, 200-day trend breadth). Breadth here is **all 20 available candidates**, not the final trade-eligible universe; cross-sectional ranking and breadth eligibility are not final. This is diagnostic code, not the official new feature contract.

Recomputing prefixes ending 2013-12-31 and 2020-12-31 yielded exactly the same feature rows as computing on the full development panel then truncating. These are two no-future-input tests, not certification of historical data vintage, all edge cases, model labels or a complete walk-forward pipeline.

## Training-only redundancy check

Pooled Pearson correlations used 640 complete rows (32 months × 20 ETFs) between 2007-02-28 and 2009-09-30, the historical 2013 fold's inner-training decision dates. Final-project folds are not frozen. Observations are dependent and shared market variables repeat across ETFs. Examples with |r| ≥ 0.90:

- 63-day volatility / 63-day downside risk: 0.989.
- Full-year momentum / year momentum skipping the latest month: 0.969.
- 126-day momentum / distance from 200-day moving average: 0.951.
- 63-day / 126-day volatility: 0.918.
- 126-day momentum / volatility-scaled 126-day momentum: 0.904.

These descriptive numbers do not imply significance or predictive improvement, and no feature was removed or selected from them. Any selection/preprocessing must be fit within the relevant training fold and recorded before final evaluation.

## Deliverables and next handoff

- `access_audit.json`: timestamps, yfinance flags, 20 tickers, row checks, SHA-256, corporate actions, package/platform versions.
- `raw_development/`: 20 local provider snapshots, **do not publish to GitHub without checking provider terms**; no `Adj Close` column.
- `DIAGNOSTIC_NOT_FOR_BACKTEST/`: diagnostic daily panel, 20-feature monthly data, receipts and training-only correlation summary.
- `environment_freeze.txt`: actual installed packages in the isolated Mac environment, not evidence of cross-platform determinism.
- Source scripts: `experiments/final_20261202/download_audit.py`, `build_diagnostic.py`, `training_diagnostics.py`. The downloader refuses to overwrite an existing output directory.

M1/M2: resolve all flagged corporate actions / source conventions, breadth eligibility and data acceptance, then define and implement reproducible revised labels/features/folds and model pipeline. M3: record chronology, issue ownership, exposure review and approved decisions. M4/M5: independently reproduce with hashes, environment and comparison logs. No team freeze or one-shot holdout authorization is implied by this audit. The due date is close: if an audit or implementation cannot be completed, report the limitation rather than invent results or claim completion.

## Additional evidence and tests

- OCC's historical notices report IJR 2-for-1 effective 19 January 2017 and IJK 4-for-1 effective 19 October 2020, matching the dates and ratios returned by Yahoo. These are clearinghouse summaries and do not independently validate Yahoo historical price, volume, corporate-action or dividend values: https://infomemo.theocc.com/infomemos?number=40438 and https://infomemo.theocc.com/infomemos?number=47627.
- An independent secondary explanation reports an XLF/XLRE share distribution in September 2016: https://www.iclub.com/faq/Home/Article?category=2&id=547. This is a lead for review, not proof that Yahoo's 1.231 field or the model's cash/share handling are correct. Do not treat the event as an ordinary split without reconciliation.
- RSP's 2006 event remains unverified against an issuer or clearinghouse primary source in this audit.
- Two additional synthetic unit tests passed: future-return perturbation leaves earlier features unchanged, and a missing intermediate return causes the diagnostic feature computation to fail rather than silently stitch history. They do not verify the complete data builder, real exchange calendars, dividends or model integration.

## Backup candidates — preliminary source check only

Under the coordinator's earlier instruction to propose replacements when needed, four U.S. equity ETF backup candidates were retrieved for the same development-only range without changing the main 20: IWB, IWS, IWN and IWP. Each returned 4,529 XNYS sessions, with no flagged OHLCV or zero-volume rows. Yahoo reported no split events for IWB and IWN in the requested period; IWS had one reported event (2008-07-24, 3.0) and IWP had two (2008-07-24, 2.0; 2020-12-07, 2.0). These are vendor records and require independent source, dividend, vintage, volume, mandate and overlap checks; no-split is not PIT certification and does not establish there are no other corporate actions. Do not interpret these probes as approval or replace the roster automatically. The separate `backup_candidates/access_audit.json` records scope and hashes; four backup raw snapshots remain local and are excluded from the ZIP.

## Update — TEJ access and separate development baseline

The coordinator successfully signed in to TEJ NEXT; on 1 December the US tab displayed no table and searches for ETF and price returned no matches, while Taiwan modules were visible. This does not establish whether the cause is licensing, entitlement, loading or TEJ product coverage. No TEJ US data were obtained. LSEG connector returned reauthentication required and the coordinator reported LSEG unavailable.

Coordinator approved a provisional substitute basket for an exploratory development trial: RSP→IWB, IJR→IWN, IJK→VUG, XLF→VTV. None has a split reported by Yahoo during the request period, but this does not confirm the absence of other corporate actions, historical unit/vintage issues or cross-sectional overlap. XLF is no longer a standalone sector ETF in this alternative basket. `PROPOSED_REPLACEMENT_NOT_APPROVED/` preserves the candidate inputs and diagnostics; they remain not team-frozen.

A separate preliminary Rule-only exploratory run is in `RULE20_DEVELOPMENT_DIAGNOSTIC/README_VI.md`. It uses the old fixed latched kill-switch, not the proposed final dynamic state machine, and does not constitute ML or a final accepted backtest. It retains Yahoo's known missing QQQ dividend; the coordinator has been asked whether to create a separately versioned Nasdaq-sourced correction. No holdout run or independent reproduction occurred.
