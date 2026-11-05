# SECTION 3: DATA AND POINT-IN-TIME CORRECTNESS

We use free Yahoo Finance daily bars for five ETFs (route B), rebuild total returns ourselves, and disclose one point-in-time failure: the universe was chosen with hindsight. Evidence: `notebooks/02_data.ipynb` and `results/data_quality/`.

## 3.1 Source and regeneration

Data come from yfinance 1.4.0 with `auto_adjust=False`, `actions=True`, `repair=False`, for SPY, QQQ, IEF, TLT and GLD, 2006-01-03 to 2023-12-29. The team's model runs use a frozen snapshot downloaded on 27 October 2026, with hashes in `results/data_quality/download_manifest.json`. A later download produced identical headline tables on 31 October 2026, because only the unused `Adj Close` column drifts.

```bash
python scripts/download_development.py --init-snapshot
python scripts/build_dataset.py
```

The output is one long Parquet file, `data/processed/panel.parquet`, with one row per NYSE session and ETF. Raw and processed data are not in Git.

## 3.2 Four locked items

| Item | Treatment |
|---|---|
| Timestamp | NYSE calendar, New York dates. A bar is known after the 16:00 ET close. Signals use the month-end close; orders fill at the next 09:30 ET open. |
| Corporate actions | Vendor OHLC is split-adjusted, not dividend-adjusted. We add each distribution on its ex-date. `Adj Close` is excluded: on 2023-12-29 TLT's Adj Close / Close is 0.889, so it embeds dividends paid after 2023. |
| Identifiers | Ticker is the identifier. QQQ traded as QQQQ from 2004 to March 2011; the vendor stitches the history. February–April 2011 shows no gap and no abnormal move. |
| Revisions | No historical vintages are available from free sources. We record hashes and compare later downloads using `stable_sha256`, which excludes `Adj Close`. |

## 3.3 Point-in-time checklist

| Level | Result | Evidence and bias direction |
|---|---|---|
| Values | PASS, with a limitation | Features use bars dated at or before the decision close. Vintages cannot be verified, so vendor revisions remain possible. |
| Universe | FAIL, disclosed | The fixed menu was chosen in 2026, knowing all five survived. No closed ETFs are included. Absolute returns are biased upward, especially through QQQ; Rule-versus-ML comparisons share the menu and are less affected. |
| Identifiers | PASS | One ticker change, handled by the vendor and checked as above. |

## 3.4 Data quality report

![w=3.0](results/figures/tlt_raw_vs_adj.png) ![w=3.0](results/figures/coverage.png)

Left: dividends matter. TLT returned +86% with dividends and +7.7% on price alone, and our total return matches Yahoo's `Adj Close` return within ±0.01% over the period. Right: all five ETFs have prices and pass the liquidity screen (63-session median dollar volume at least USD 5M) in every month of 2007–2023.

| Check (2006–2023) | SPY | QQQ | IEF | TLT | GLD |
|---|---|---|---|---|---|
| Sessions | 4,529 | 4,529 | 4,529 | 4,529 | 4,529 |
| Missing sessions, extra rows, duplicates | 0 | 0 | 0 | 0 | 0 |
| OHLC violations, zero-volume days | 0 | 0 | 0 | 0 | 0 |
| Distributions in vendor data | 72 | 75 | 216 | 215 | 0 |
| Matching an independent source within USD 0.001 | 71 | 46 | 216 | 215 | n/a |
| Left the sample | 0 | 0 | 0 | 0 | 0 |

Missing sessions are flagged and never forward-filled; none occurred. Inception dates (1993–2004) precede the sample and were checked on issuer pages. Independent sources are State Street, iShares and Nasdaq; Nasdaq covers QQQ only from June 2012. Vendor split records show none in the period, and distribution amounts are consistent with that; we did not confirm this from issuer corporate-action notices.

Exceptions, all kept and disclosed (`results/data_quality/distributions/README.md`):

- The vendor misses two distributions: QQQ 2020-09-21 (USD 0.38824) and TLT 2012-11-01 (USD 0.269553). Each understates one day's total return, by 0.145% and 0.219%.
- SPY 2021-12-17 differs by USD 0.0034, which is negligible. The issuer file's payable date for SPY 2006-06-16 precedes its record date, so we treat that date as unknown.
- SPY rose 14.5% on 2008-10-13 in vendor closes, but issuer NAV rose 11.56%. Closes sat 1.6% below and 1.0% above NAV under stress. No second closing-price source was available; only close-based features are affected.

## 3.5 What could break this

- **Hindsight universe.** A real investor in 2006 might have chosen differently. A $50M liquidity screen would have removed IEF for 42 months, so the USD 5M threshold is itself a choice.
- **Vendor revisions.** Yahoo can change history; hashes detect this but cannot prevent it, and no vintage record exists.
- **Unverified history.** 29 QQQ distributions have no independent source: 27 before June 2012 and two in 2012 that the Nasdaq feed omits.
- **Dividend timing.** Returns count dividends on the ex-date, while cash arrives later (median 42 days for SPY, 39 for QQQ, 6 for IEF and TLT).
- **Holdout exposure.** No model or metric has used 2024–2025, but an early notebook downloaded prices through 2025, and issuer files contained later distributions. This is logged in the research ledger.
