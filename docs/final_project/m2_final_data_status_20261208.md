# M2 final data status — 8 December 2026

**Status:** development-only. The 20-ETF snapshot is a candidate, not yet accepted by M1 or frozen. No 2024–2025 data were requested or read for this document (`holdout_evaluations: 0`). Operator: M2's Windows machine with an AI assistant; this is not an independent review.

This document covers tasks M2-02, M2-03 and M2-04 of the team plan (`docs/ML4T_Phan_cong_v4.xlsx`). Earlier M2 evidence: `evidence/m2_20261204/` and the decisions in PR #19.

## 1. One snapshot for the whole team (M2-02)

**Candidate universe (20):** SPY, QQQ, IWM, IWD, IWF, IWB, MDY, IWN, IJH, VUG, IYR, XLE, VTV, XLK, XLV, XLI, XLP, XLU, XLY, XLB. The dates are 2006-01-03 to 2023-12-29: 4,529 XNYS sessions per ticker and 90,580 panel rows.

| Layer | M1 (Mac) | M2 (Windows) | Same? |
|---|---|---|---|
| 24 raw Yahoo CSVs | 1 Dec download | 4 Dec download | **Byte-identical, 24/24** (`evidence/m2_20261204/hash_comparison_with_m1.txt`) |
| Corrected QQQ CSV (one dividend added, 2020-09-21) | `cb39ae…` | `50432b…` | Bytes differ. M1's file was written by the old script, which rewrote the whole CSV through pandas and changed float digits in about 1,800 rows (at most 5.7e-14). M2's file is the raw file with one line changed. |
| `panel_corrected.parquet` | `18a7f9…` (input of all 8 December runs) | `d09a7e…` | Bytes differ, as expected: different QQQ digits and different pandas/pyarrow metadata |
| `features_monthly_corrected.parquet` | `aad572…` | `cfd898…` | Same reason |

The byte hashes cannot settle whether the values agree, so M2 added `experiments/final_20261202/content_fingerprint.py`. It hashes values, not bytes, and records both an exact hash and a hash rounded to 12 significant digits. M2's result is in `evidence/m2_20261208/content_fingerprint_m2.json`:

| File | Rows | Exact content hash | Rounded-12 content hash |
|---|---|---|---|
| panel_corrected.parquet | 90,580 | `11729f291c8d…` | `36585ba198f9…` |
| features_monthly_corrected.parquet | 4,320 | `4ef09c9d3169…` | `170d3b03f911…` |
| QQQ_2006_2023.csv (corrected) | 4,529 | `9472170b662e…` | `7f89fc5b53f8…` |

Hashes of the 20 raw candidate CSVs are in `evidence/m2_20261208/candidate_raw_sha256.json`.

**Action for M1** (one command; it sends no data and refuses 2024+ dates):

```bash
python experiments/final_20261202/content_fingerprint.py <M1 panel_corrected.parquet> <M1 features_monthly_corrected.parquet> <M1 corrected QQQ_2006_2023.csv> --output fingerprint_m1.json
python experiments/final_20261202/content_fingerprint.py --compare docs/final_project/evidence/m2_20261208/content_fingerprint_m2.json fingerprint_m1.json
```

**Proposed rule for the official snapshot** (M1 decides, M3 records):
- If every table is `IDENTICAL_VALUES` or `EQUAL_TO_12_SIGNIFICANT_DIGITS`, the official snapshot is **M1's files** (`18a7f9…` and the others). The 8 December receipts already reference them, so no run needs to be repeated. M2's files are recorded as an equivalent copy, and `setup.yaml` v4 lists M1's byte hashes plus the rounded-12 content hashes. M4/M5 then check their copy with the content hash, not the byte hash.
- If any table is `DIFFERENT`, stop. The report names the differing columns; diff them before the freeze.

## 2. Open data issues and bias direction (M2-03)

"Bias" means the likely effect on reported results if the issue is left as it is.

| # | Issue | Evidence | Treatment | Likely bias | Status |
|---|---|---|---|---|---|
| D1 | **Universe chosen in 2026** from ETFs that survived to 2023. Four originals (RSP, IJR, IJK, XLF) were replaced because their vendor split records were hard to verify | ledger 2 Dec; `stage_backup_candidate.py` | Disclose; not survivorship-free | Absolute returns of every strategy and of the equal-weight benchmark likely **overstated**; effect on Rule vs ML unknown | Disclosed, cannot be fixed |
| D2 | **Post-2023 2-for-1 split back-applied** by Yahoo to XLB, XLE, XLK, XLU, XLY | Issuer distributions ≈ 2× Yahoo's (PR #19) | Kept (M2 decision 4 Dec): returns and dollar volume unchanged | **Negligible** on returns and liquidity screen; share prices and share volumes are not the traded levels. Small effect on whole-share rounding in the account | Disclosed; inferred factor, no issuer notice |
| D3 | RSP 2006, IJR 2017, IJK 2020 splits and the XLF/XLRE 2016 spin-off (Yahoo factor 1.231) | `data_quality_20261201.md` | Tickers removed from the candidate | None for the candidate; the replacement itself is part of D1 | Closed by exclusion; the events remain unverified |
| D4 | Yahoo missed the QQQ 2020-09-21 distribution (USD 0.38824) | Nasdaq source, midterm | Additive, versioned correction | Without the fix, QQQ's return that day would be understated by about 0.2% | Fixed |
| D5 | **Dividend cash timing**: 189 of 1,444 events have no verified payable date (VTV and VUG 144, QQQ 30, the other 15 spread over IJH, MDY, SPY and the eight XL\* funds: amount differences, January 2024 payments, one payable-before-record row) | `pay_dates_20.csv`, `verified_pay_dates_receipt.json` | Primary accounting keeps **all** dividends out of buying power; partial release (1,255 events) only as a sensitivity | Primary run **understates** returns of every account, more for high-yield holdings (XLU, XLP) and for SPY buy-and-hold, which can never reinvest. Comparisons are not normal total-return comparisons | Disclosed; coordinator choice |
| D6 | 11 distribution amounts differ from the issuer (eight XL\* on 2006-09-15, IJH 2006-06-23, SPY 2021-12-17 −USD 0.0034, XLP 2009-12-18) | `pay_dates_20.csv` | Vendor value kept | Negligible: one day's return off by less than a few basis points | Disclosed |
| D7 | **No vendor vintages**: Yahoo can revise history; volumes and corporate actions are not point-in-time | `data_quality_20261201.md` | Re-download comparisons by hash (24/24 identical on 1 and 4 Dec) | Unknown direction | Disclosed |
| D8 | Breadth feature uses the 20-ETF menu itself | PR #19 decision 5 | All 20; identical to the liquidity-eligible definition over the usable sample | Inherits D1 hindsight | Disclosed |
| D9 | Three December 2023 distributions pay in January 2024 | `pay_dates_20.csv` | Restricted in development | Negligible; they are development dividends, not holdout prices | Disclosed |
| D10 | Holdout period: 2024-05-28 move to T+1 settlement | M3 open question 10 | M1 to decide in `setup.yaml` v4 | Small; affects cash release only | Open (M1) |

## 3. Holdout download procedure (M2-04, used in M2-06)

`experiments/final_20261202/download_holdout_20.py` is ready and tested on invented data only (7 synthetic tests). It is **locked** and does not touch the network unless every gate passes:

1. A freeze record (JSON) exists with `freeze_tag`, `freeze_commit`, `setup_version`, `universe` (20 tickers), `development_raw_sha256` and `approved_by` naming at least M1 and M3.
2. The checkout is exactly the tagged freeze commit, with no changes to tracked files.
3. The frozen development CSVs on disk match the hashes in the record.
4. The operator types the exact confirmation sentence in `CONFIRM_TEXT`.
5. `results/data_quality/holdout_access_20.json` does not exist yet. The script creates it **before** the first request (exclusive create), so a second attempt or a crash cannot download again silently.

It requests 2024-01-01 to 2025-12-31, drops `Adj Close`, writes one CSV per ticker to `outputs/holdout_20/` (outside Git), and records rows, dates, dividends, splits and hashes. It never prints prices. If a ticker fails, the status is `INCOMPLETE_DO_NOT_RETRY_WITHOUT_TEAM_DECISION`; a retry needs a ledger entry.

Freeze record template (M1 fills it in at G-02; M3 checks it):

```json
{
  "freeze_tag": "final-freeze-YYYYMMDD",
  "freeze_commit": "<40-character commit of the tag>",
  "setup_version": "<setup.yaml v4 version string>",
  "universe": ["SPY", "QQQ", "IWM", "IWD", "IWF", "IWB", "MDY", "IWN", "IJH", "VUG",
               "IYR", "XLE", "VTV", "XLK", "XLV", "XLI", "XLP", "XLU", "XLY", "XLB"],
  "development_raw_sha256": {"SPY_2006_2023.csv": "<sha256>", "...": "..."},
  "approved_by": ["M1 <date>", "M3 <date>"]
}
```

## What could break this?

The candidate data are one vendor's history, reviewed by the same people who built the strategy. The universe was chosen with hindsight (D1). The content fingerprint shows only that two copies agree, not that the data are correct. The downloader's gates protect against accidental reuse, but they rely on the team keeping the access record and the tag; they are not tamper-proof.
