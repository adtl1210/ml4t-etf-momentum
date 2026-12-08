# Final report — Sections 3 and 4 (draft by M2, 8 December 2026)

**Draft status:** development data only; the snapshot is a candidate, not yet frozen. Numbers come from `outputs/m2_final_20261201/FINAL_DEV_CANDIDATE_QQQ_CORRECTED_NOT_FROZEN/` (panel content hash `11729f291c8d…`, see `docs/final_project/evidence/m2_20261208/`). After the freeze, every number must be re-taken from the single end-to-end run (guide §6, last check) and the hashes updated. Target length: §3 1.5 pages, §4 2 pages.

---

## 3. Data

**Source and scope.** Daily open, high, low, close, volume, dividends, capital gains and split fields come from Yahoo Finance through `yfinance` 1.4.0, without `Adj Close`. The data cover 20 U.S. equity ETFs over 2006-01-03 to 2023-12-29: 4,529 XNYS sessions per ticker and 90,580 panel rows. The universe is SPY, QQQ, IWM, IWD, IWF, IWB, MDY, IWN, IJH, VUG, IYR, XLE, VTV, XLK, XLV, XLI, XLP, XLU, XLY and XLB. Downloads stop at 2023-12-29; the 2024–2025 holdout has never been requested for this universe. Raw files stay outside Git because of the provider's terms. The repository records their hashes and the scripts that rebuild them (README, "Final project").

**Point-in-time checks.** We check three levels.
- **Values: PASS with exceptions.** Returns are rebuilt from raw prices plus distributions on the ex-date. `Adj Close` is excluded because Yahoo back-adjusts it with distributions paid after the data end. Every feature is computed from information available at the decision close. Recomputing all features on panels truncated at 2010-06-30, 2016-03-31 and 2019-12-31 reproduces the full-panel values to 1e-12, so no feature reads future rows.
- **Corporate actions: PASS with one disclosed exception.** For XLB, XLE, XLK, XLU and XLY, issuer distributions are twice Yahoo's. This implies a post-2023 2-for-1 split that Yahoo applied backwards. Returns and dollar volume are unaffected, but share prices and share volumes are not the levels that traded.
- **Universe: FAIL (disclosed).** The 20 ETFs were chosen in 2026 from funds that survived to 2023. Four original choices (RSP, IJR, IJK, XLF) were replaced by IWB, IWN, VUG and VTV because their vendor split records could not be verified. The menu therefore carries hindsight. Absolute returns of every strategy and of the equal-weight benchmark are likely overstated; the effect on the Rule-versus-ML comparison is unknown.

**Data quality summary.**

| Check | Result |
|---|---|
| Sessions | 4,529 per ticker; 0 missing, 0 extra against the XNYS calendar |
| OHLCV sanity | 0 rows with non-positive prices, high below open/close, or negative volume |
| Re-download | 24 of 24 files byte-identical between M1 (1 Dec, Mac) and M2 (4 Dec, Windows) |
| Distributions | 1,444 vendor events; 1,255 matched to State Street, iShares or Nasdaq within USD 0.001 with a verified payable date; 189 without (VTV and VUG 144, QQQ 30, other 15) |
| Vendor error fixed | QQQ 2020-09-21 distribution (USD 0.38824) missing in Yahoo; added as a versioned correction |
| Dividend cash | Primary accounting keeps all distributions out of buying power; partial release on verified payable dates is a sensitivity only |
| Snapshot agreement | Value-level fingerprints (`content_fingerprint.py`) to compare team copies; Parquet byte hashes differ across library versions |

The full issue list, with bias direction, is in `docs/final_project/m2_final_data_status_20261208.md` (D1–D10).

**What could break this?** The data come from one vendor with no historical vintages. Yahoo can revise history, and our agreement checks show only that two downloads three days apart were identical, not that they are correct. The universe is survivor-selected (FAIL above). Restricting all dividends understates returns, most for high-yield funds and for SPY buy-and-hold. The inferred split factor for five funds rests on dividend ratios, not on an issuer notice.

---

## 4. Labels and features

**Label.** The decision is made at the close of the last trading day of month t. The position is entered at the next session's open (the first open of month t+1) and exited at the open after the next month-end decision (the first open of month t+2). Concretely: `target = (open_exit + distributions in (entry, exit]) / open_entry − 1` (`src/etfmom/labels.py`). This is the same price convention as the backtest's fill rule (orders fill at the next open), and cash earns zero. A training label is used only if its exit date is before the first decision of the evaluation block (purge). There are 214 decision months and 4,280 labelled rows in 2006–2023; the last label ends 2023-12-01.

**Features.** All 20 features use daily total returns known at the decision close and are sampled at month ends. They are complete for all 20 ETFs from 2007-02-28.

| Group | Features | Definition |
|---|---|---|
| Momentum | mom_21, mom_63, mom_126, mom_252_full | Total return over 21 / 63 / 126 / 252 sessions |
| | mom_252_skip21 | Return from t−252 to t−21 (12-1 momentum; the Rule's signal) |
| | mom_126_vol | mom_126 ÷ rvol_63 |
| | rel_mom_spy_63 | mom_63 minus SPY's mom_63 |
| | cs_rank_mom_126 | Cross-sectional percentile of mom_126 |
| Reversal / trend | rev_5 | −(5-session return) |
| | dist_ma200 | Total-return index ÷ its 200-session mean − 1 |
| Risk | rvol_21, rvol_63, rvol_126 | Annualised standard deviation of daily returns |
| | rvol_ratio_21_63, downside_63, mdd_63 | Volatility ratio; downside deviation; drawdown from the 63-session high |
| | beta_spy_126 | Rolling beta to SPY |
| Market state (same for all ETFs) | corr_spy_iwm_63, spy_rvol_pct, market_breadth_ma200_all20 | SPY–IWM correlation; expanding percentile of SPY rvol_21; share of the 20 above their 200-session mean |

Five pairs are highly correlated in the first training window (|ρ| ≥ 0.9): rvol_63 and downside_63 (0.99), mom_252_skip21 and mom_252_full (0.97), mom_126 and dist_ma200 (0.95), rvol_63 and rvol_126 (0.91), mom_126 and mom_126_vol (0.91). None was removed.

**Triage, including failures.** We computed each feature's monthly cross-sectional Spearman IC against the label, using only decisions whose label ends before the first walk-forward decision (2013-01-31): 71–83 months, depending on warm-up. Means have Newey–West 95% intervals (3 lags). The full output is `evidence/m2_20261208/feature_triage_pre2013.json`. This was a description, not a filter: no feature was selected or dropped on it. It was run on 8 December, after the 2013–2023 development results had been seen.

| Feature | Mean IC | 95% CI | Months |
|---|---:|---|---:|
| mom_21 | +0.058 | [−0.017, +0.132] | 82 |
| mom_63 | +0.030 | [−0.053, +0.114] | 80 |
| rel_mom_spy_63 | +0.030 | [−0.053, +0.114] | 80 |
| beta_spy_126 | +0.030 | [−0.068, +0.128] | 77 |
| mdd_63 | +0.028 | [−0.050, +0.105] | 80 |
| rvol_126 | +0.026 | [−0.071, +0.123] | 77 |
| mom_252_full | +0.006 | [−0.087, +0.100] | 71 |
| downside_63 | +0.006 | [−0.086, +0.098] | 80 |
| rvol_21 | +0.004 | [−0.079, +0.088] | 82 |
| rvol_63 | +0.001 | [−0.094, +0.097] | 80 |
| dist_ma200 | −0.011 | [−0.098, +0.075] | 74 |
| rvol_ratio_21_63 | −0.011 | [−0.080, +0.059] | 80 |
| **mom_252_skip21 (Rule)** | **−0.012** | **[−0.110, +0.085]** | 71 |
| mom_126 | −0.053 | [−0.131, +0.025] | 77 |
| cs_rank_mom_126 | −0.053 | [−0.131, +0.025] | 77 |
| mom_126_vol | −0.055 | [−0.129, +0.019] | 77 |
| rev_5 | −0.062 | [−0.133, +0.008] | 83 |
| corr_spy_iwm_63, spy_rvol_pct, market_breadth_ma200_all20 | — | not rankable: same value for every ETF | — |

**Reading.** No feature's interval excludes zero before 2013. The Rule's own signal, 12-1 momentum, has a mean IC of −0.012 in this window. Among these 20 overlapping U.S. equity ETFs, cross-sectional momentum was not detectable in 2007–2012, a period dominated by the 2008 crash and rebound. This is a failure of the premise in the pre-sample. It does not refute momentum, because about six years of monthly data with highly correlated assets give wide intervals. Signs alternate within the momentum family: short horizons are positive, 6-month horizons negative. The three market-state features cannot rank ETFs on their own. They are used only as interactions in the ML models and in the risk overlay.

**What could break this?** The triage window is short (71–83 months) and contains one dominant regime. The 20 ETFs overlap heavily (for example SPY, IWB and IWD), so the cross-section has far fewer than 20 independent bets, and ICs are noisy. Breadth and the market-state features are defined on the hindsight menu. The highly correlated pairs give the ML models redundant inputs. Finally, the triage was run after development results had been seen, so it is a description, not a test.
