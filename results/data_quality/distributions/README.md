# Distribution reconciliation — vendor snapshot vs. independent sources (31 October 2026, M2)

Closes the open data items from M1's audit of 28/10/2026 (distribution amounts, payable dates, SPY exceptions), as far as free sources allow. Development period only (ex-dates 2006-01-03 .. 2023-12-29); no holdout data used.

Reproduce from the repo root (the snapshot must pass `python scripts/verify_snapshot.py` first):

```bash
python scripts/fetch_issuer_distributions.py   # source_<SYMBOL>.csv, sources.json
python scripts/reconcile_distributions.py      # reconciliation.csv, pay_dates.csv, summary.json
```

## Sources

| ETF | Independent source | Coverage in 2006–2023 |
|---|---|---|
| SPY | State Street SPDR historical distributions workbook (issuer) | full |
| IEF, TLT | iShares fund "Data Download", Distributions sheet (issuer) | full |
| QQQ | Nasdaq dividend API (listing exchange). Invesco's site exposes no machine-readable history for QQQ. | from 2012-06-15 only |
| GLD | — (grantor trust holding gold; pays no distributions) | vendor shows 0 events, consistent |

URLs, retrieval time and SHA-256 of every raw download are in `sources.json`. The raw files also contained 2024+ rows (and, for iShares, NAV history), so they were parsed in memory, filtered to ex-date < 2024-01-01 and never stored. During the first manual inspection of the SSGA workbook (before the filter existed), three 2026 SPY dividend amounts were printed to the console; no prices or returns were read and nothing was computed from them.

## Results (tolerance ±0.001 USD per share)

| ETF | Vendor events | Match | Amount differs | Missing in vendor | Missing in source | Not covered by source |
|---|---|---|---|---|---|---|
| SPY | 72 | 71 | 1 | 0 | 0 | 0 |
| QQQ | 75 | 46 | 0 | **1** | 2 (source gap) | 27 (2006-03-17 .. 2012-03-16) |
| IEF | 216 | 216 | 0 | 0 | 0 | 0 |
| TLT | 215 | 215 | 0 | **1** | 0 | 0 |
| GLD | 0 | — | — | — | — | — |

All matched amounts agree within 0.0005 USD, i.e. the vendor rounds to three decimals.

## Exceptions

| # | ETF | Ex-date | Finding | Effect on returns | Status |
|---|---|---|---|---|---|
| 1 | QQQ | 2020-09-21 | **Missing in vendor data**: source shows 0.38824 USD (record 2020-09-22, payable 2020-10-30); the vendor row has Dividends = 0. | That day's total return is understated by 0.145% (0.24% → 0.39%), and every label/feature window containing the day by the same amount. | Vendor error. Decision for M1 (see below). |
| 2 | TLT | 2012-11-01 | **Missing in vendor data**: source shows 0.269553 USD (record 2012-11-05, payable 2012-11-07); neighbouring months all match. | Understated by 0.219% (−0.82% → −0.60%). | Vendor error. Decision for M1. |
| 3 | SPY | 2021-12-17 | Vendor 1.633 vs issuer 1.636431 (−0.003431 USD). | 0.0007% of price; negligible. | Explained; keep vendor value, disclose. |
| 4 | SPY | 2006-06-16 | Issuer workbook lists payable 2006-06-16, before record 2006-06-20. Every other SPY event pays 39–47 days after ex-date, so this is a typo in the issuer file, not in our data. | None (the amount matches; the project reinvests on the ex-date). | Explained; do not repair the date silently. For a cash engine, treat the payable date as unknown (≈ end of July 2006 by SPY's usual pattern). |
| 5 | QQQ | 2012-09-21, 2012-12-21 | Present in vendor (0.200, 0.367), absent from the Nasdaq feed. | — | Source gap; not verifiable with this source. |
| 6 | QQQ | 2006-03 .. 2012-03 | 27 vendor events before the Nasdaq feed starts. | — | Not reconciled; disclosed limitation. |

## Payable dates for the cash engine (`pay_dates.csv`)

Vendor events with the source's record and payable dates. Median days from ex-date to payment: **SPY 42 (max 47), QQQ 39 (max 46), IEF and TLT 6 (max 9)**. M1's engine currently withholds all dividend cash from buying power because payable dates were unverified; this table lets the engine release each dividend on its payable date. Events without a source date (QQQ before 2012-06 and the two 2012 gaps; SPY 2006-06-16) need a stated fallback, e.g. ex-date + the symbol's maximum observed lag.

## Splits and raw units

The vendor snapshot reports 0 split events for all five ETFs in 2006–2023, and the reconciled distribution amounts are on the same per-share basis as the issuers' (no factor-of-two style gaps), which is consistent with no split in the period. This is a consistency check on the data, not a confirmation from issuer corporate-action notices.

## What remains open

- **Vintage:** free sources give today's version of the history, not what was published at each date. Disclosed as a limitation; cannot be closed with free data.
- **QQQ 2006–2011:** needs a second source (e.g. the trust's annual reports) if the team wants full coverage.

## Decision needed (M1)

Exceptions 1–2 are vendor errors that slightly understate QQQ and TLT total returns on two days. Options: (a) keep the frozen snapshot and disclose (impact ≤ 0.22% on one month each); (b) patch the two dividends from the issuer/exchange source. Option (b) changes model inputs, so per the team flow it must be written in the ledger before the next run, and it changes the snapshot hashes that M4/M5 reproduce against. Recommendation: (a) for the current development round and freeze, and list both in Section 3 "What could break this".
