# Retained experiment inventory and PIT source review — 11 December 2026

## Inventory and search completeness

`experiments/final_m1_development/inventory_evidence.py` indexes retained receipts, plans, calibration files, search tables and ledgers in local project outputs and repository `results` and `docs/final_project`. The execution indexed 116 matching files with 83 unique byte hashes; 33 occurrences share a hash with another indexed file. A byte hash identifies an exact file copy; it does not prove two different files contain independent trials or the same economic experiment.

Explicitly expanded records include:

| Retained design | Unit | Retained count | Evidence |
|---|---|---:|---|
| Five-ETF v3 | Ridge candidate fits across 11 annual folds | 187 | `results/m1_v3/tables/inner_search.csv` |
| Five-ETF v3 | LightGBM Optuna trials across 11 folds | 44 | same search table |
| Final 20-ETF timing v2 | Ridge parameter-by-fold evaluations | 33 | `final20_v2_model_candidates.csv` |
| Final 20-ETF timing v2 | LightGBM parameter-by-fold evaluations | 22 | same table |
| Final 20-ETF timing v2 | A/B/C risk candidate-by-fold-by-strategy evaluations | 132 | `final20_v2_risk_candidates.csv`; 33 each for Rule, TSMOM, Ridge and LightGBM |

The source scan also expands 374 rows from recognized JSON search and calibration schemas, deduplicating exact source bytes. They include overlapping old and new designs; the count is not additive with the five rows above. Some evidence remains in ledgers, different schemas, archives or personal recollection and was not converted into structured trial rows. The resulting index and extracted tables are in `results/trial_inventory_20261211/`; the JSON receipt includes file hashes and limits. These are **recorded evaluations, not independent strategies**: folds reuse history, fitted candidates share data, risk variants depend on models and some results are replays. No algorithm can recover removed, undocumented or never-recorded decisions from available files. A complete historical decision inventory and effective trial count are not established, so the project must keep official DSR as N/A. The prior hypothetical DSR sensitivity remains illustrative.

## Sources investigated for a point-in-time upgrade

| Source | Verified scope | Cost/access check | Fit for this project |
|---|---|---|---|
| [SEC EDGAR public submissions](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) | Company submission histories and filing metadata; public API documentation says no API key | Free public access | Useful to collect dated primary-source fund filings and corporate-action announcements. Not an ETF daily open/high/low/close/volume or complete dividend-pay-date feed. |
| [SEC Form N-PORT data](https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets) | Publicly disseminated fund portfolio filings, quarterly dataset publication | Free public download | May document disclosed fund holdings, but those holdings are not this project's ETF-universe membership and reporting-period dates are not publication dates. Not a source of all required daily ETF prices. |
| [iShares Form 497](https://www.sec.gov/Archives/edgar/data/1100663/000119312523298660/d611816d497.htm) and [State Street announcement](https://investors.statestreet.com/investor-news-events/press-releases/news-details/2025/State-Street-Investment-Management-Announces-Share-Splits-for-Five-Select-Sector-SPDR-ETFs/default.aspx) | Primary-source announcement of IJH 5:1 and the five sector-fund splits respectively | Public pages verified | Helpful event-level cross-checks. A few issuer documents do not certify all dates, distribution amounts, shares or historical volumes. |
| [Sharadar documentation](https://sharadar.com/docs/faqs) | As-reported fundamentals by filing date; fund/stock price tables include adjustment conventions | Vendor says bulk-history access depends on subscription permissions | Candidate for licensed/university access only; the verified PIT statement concerns fundamentals, not a proven full point-in-time ETF OHLCV/corporate-action archive. Free full access to the required ETF panel was not established. |
| [Nasdaq Data Link Sharadar SEP sample](https://data.nasdaq.com/databases/SEP/documentation?anchor=sample-data) | Documentation describes a limited free stock sample | Limited sample, not a verified free full ETF history | Not sufficient as a free 2006–2025 panel of the selected 20 ETFs. |
| [Alpha Vantage Daily Adjusted](https://www.alphavantage.co/documentation/#dailyadj) | Describes as-traded OHLCV with adjusted close and historical splits/dividends | Documented as a premium API function | Does not meet the project's free-only constraint as verified here; contemporaneous vintage and 20-ETF entitlement still need confirmation. |
| [Public S&P 500 research dataset](https://github.com/Johnbrick123/sp500-data) | Maintainer reports reconstructed S&P membership and mixed-source prices, including ETFs | Public repository; licenses/coverage for individual components require review | Potential cross-check, not validated as independent PIT ETF bars. Its README says Yahoo-derived close is split-adjusted and it is updated; reproducible adjustment is not proof of historical publication vintage. |

The SEC explicitly says its filing acceptance timestamp is not a timestamp indicating first availability on sec.gov and does not guarantee the dissemination lag ([SEC FAQ](https://www.sec.gov/about/webmaster-frequently-asked-questions)). A PIT ingestion rule must store a verifiable availability time or use a clearly disclosed conservative lag; period-end dates and current revised values alone do not prove historical availability. The SEC dataset's disclosure schedule also cannot be assumed to be contemporaneous with the reported holdings date.

`experiments/final_m1_development/pit_asof_contract.py` is a tested, fail-closed selector for records that already carry an independently sourced, timezone-aware `available_at`. It excludes later releases/revisions, rejects missing or conflicting timestamps, and preserves the latest available vintage. It does not verify the timestamp claim, create a source, determine whether a future effective event should enter a feature, or retrofit the existing pipeline into a PIT system. Four synthetic tests passed.

**Conclusion:** A free, complete, historically vintage-preserving 20-ETF daily OHLCV + distributions + corporate actions + investable universe for 2006–2025 has not been verified. Do not relabel the Yahoo snapshot as full PIT or change the already-observed 2024–2025 evaluation into a new holdout. A prospective or separately licensed archive must be validated for all required fields, as-of times, stable identifiers, units, action adjustments and permission before migration.

## Windows scope

The user explicitly directed us on 11 December not to rerun Windows again. The earlier [Windows fixed-input inference job](https://github.com/adtl1210/ml4t-etf-momentum/actions/runs/48700509230) remains the only final-design Windows result in this work: 480 predictions and 24 selections match on fixed features and reconstructed models; 16 synthetic tests pass. It is not a complete Windows data/training/account replay and is not represented as such.
