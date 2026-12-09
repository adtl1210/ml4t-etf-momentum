# Final project: development results for review

**Classification: exploratory, post-observation, not a frozen evaluation; do not present as holdout.**

One continuous adaptive account per strategy; annual A/B/C risk selection uses a previous 24-month validation window. For Ridge and LightGBM, model and risk selection share that window. The 20-ETF historical universe is retrospective and Yahoo corporate actions and PIT are not fully certified. All dividend claims are outside buying power. Cash rate is zero and transaction costs are 5 bps per filled side.

| Account | CAGR | Daily Sharpe | Max drawdown | Average gross exposure |
|---|---:|---:|---:|---:|
| Rule_skip21 | 6.24% | 0.586 | 17.51% | 70.75% |
| TSMOM_full252 | 4.58% | 0.548 | 19.01% | 52.20% |
| Ridge | 1.21% | 0.215 | 19.23% | 34.70% |
| LightGBM | 9.79% | 1.024 | 14.29% | 66.48% |
| SPY_buyhold | 11.92% | 0.798 | 30.81% | 93.07% |
| EqualWeight20_monthly | 10.81% | 0.735 | 32.73% | 92.88% |

All metrics reproduce existing receipts, not new strategy runs. Initial NAV is USD 100,000 at 2013-01-31 and final NAV is 2023-11-30. The strategy NAV CSVs explicitly contain the initial cash row; benchmark NAV CSVs start 2013-02-01, while the benchmark metrics prepend that same initial cash row in memory. All subsequent valuation dates match exactly. The benchmark receipts count 2,728 rows including that prepended row, whereas the saved benchmark NAV CSVs each have 2,727 rows.

The benchmarks have no adaptive risk overlays and use a different backtest engine; exposure differs substantially and synthetic parity tests cover only limited scenarios. Dividend receivables are never reinvested, so benchmarks are not conventional total-return series. The prior LightGBM cross-platform discrepancy is unresolved. Results were observed before the final protocol was frozen; do not select a model based on this table and call 2024–2025 untouched without an exposure audit.

Four nested run receipt output hashes were verified against the local files. This is a same-operator verification; independent reproduction, full execution review, data vintage/PIT verification and holdout authorization remain open. No 2024–2025 market data was read for this comparison.
