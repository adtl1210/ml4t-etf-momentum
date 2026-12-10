# Exploratory adaptive evaluation: 2024–2025

**Classification:** exploratory adaptive walk-forward evaluation after inspection of evaluation-period corporate-action metadata and selected prices. This is not a pristine holdout, not a fixed-model test, and not a point-in-time-certified dataset. The research design and implementation changes are disclosed below.

The initial decision was made at the 2023-12-29 close, with a fresh USD 100,000 account, first eligible execution on 2024-01-02 and terminal NAV at the 2025-12-31 close without forced liquidation. The 2024 model was fitted on labels completed before the 2023 decision; the model was refitted at the 2024-12-31 close using completed 2024 labels for decisions executing in 2025. LightGBM parameters and risk candidate C remained fixed. Monthly rebalancing, 5 bps per filled side, zero cash interest, and restricted dividend receivables were used.

| Account | Final NAV | Total return | CAGR | Daily Sharpe, annualized | Max drawdown | Mean gross exposure | Trading costs |
|---|---:|---:|---:|---:|---:|---:|---:|
| LightGBM + risk C | $129,757 | 29.76% | 13.86% | 1.09 | −11.18% | 88.01% | $1,675 |
| SPY buy-and-hold | $147,013 | 47.01% | 21.17% | 1.29 | −18.40% | 98.14% | $50 |
| Equal-weight 20, monthly | $132,768 | 32.77% | 15.17% | 1.04 | −17.93% | 97.90% | $76 |

CAGR uses calendar days and 365.25 days per year; Sharpe uses daily net NAV returns, sample standard deviation, zero risk-free rate and √252. Maximum drawdown is from closing NAV including the initial account mark. Gross exposure is daily position value divided by NAV. All values are descriptive over one two-year period. Dividends enter NAV as receivables but never become buying power in this primary scenario, including for both benchmarks; therefore the benchmarks are not conventional dividend-reinvested total-return indices.

## Interpretation

The LightGBM account had lower total and annualized returns than both benchmarks, and a lower maximum drawdown. Its Sharpe was lower than SPY and slightly above equal-weight 20. Different holdings, market exposure and risk overlays prevent attributing the drawdown difference to a single component. The account traded substantially more: $3.35 million gross notional, or 28.37 times average daily NAV, and incurred $1,675 in modeled costs. These observations do not establish statistically significant alpha or an advantage over buy-and-hold.

The dynamic no-buy gate, hard stop and staged recovery were not triggered in this period. Consequently this evaluation does not establish whether the recovery rule works beneficially in an actual triggered market regime. Component behavior was checked separately with synthetic data.

## Data, provenance and limitations

Yahoo provided 20/20 ETFs and 502 evaluation sessions per ETF. The data adapter checked the selected development snapshot hash, each downloaded file hash, NYSE session completeness, price consistency, missing volume and documented split events. It assumed Yahoo's retrospective post-split-equivalent share basis for IJH's 5:1 split and five SPDR 2:1 splits. The events were verified against the issuer/SEC; five sector ETF 2025-11-18 prices matched the issuer's pre-split prices after multiplying Yahoo's close by two. These checks do not certify all historical prices, volume units or dividend amounts. Equivalent-share integer rounding is not necessarily actual historical share rounding.

After the download, the original protocol's split rejection rule was amended based on event metadata and selected price checks before strategy or benchmark performance was computed. This data exposure and amendment preclude a claim of an untouched, prospectively frozen holdout. Historical Yahoo adjustments and the retrospectively selected universe are not certified PIT. Some distribution completeness and pay dates remain unresolved. Prior participant exposure is uncertain; there was no independent M3 signoff or clean Windows rerun. Previous Windows/Mac LightGBM differences remain unresolved. The evaluation is a single Mac run and does not establish cross-platform reproducibility.

The Yahoo files and full risk-event files remain local. The freeze records, source-file hashes, one-shot download receipt, output hashes, model fit metadata, daily NAV, trades and post-run accounting/capacity checks are preserved with the results; the full local package also contains the risk-event files. The amended code is represented by commit `12202ef006de416a7a332a36b633b71bc14cedfa`, merged through PR #30. The local tagged checkout was reconstructed from a published commit and matching tree; it was not an independent clean clone.

Primary corporate-action sources: [SEC iShares split notice](https://www.sec.gov/Archives/edgar/data/1100663/000119312523298660/d611816d497.htm); [State Street split announcement](https://investors.statestreet.com/investor-news-events/press-releases/news-details/2025/State-Street-Investment-Management-Announces-Share-Splits-for-Five-Select-Sector-SPDR-ETFs/default.aspx). The treatment of the retrospective Yahoo share basis remains an explicit assumption.
