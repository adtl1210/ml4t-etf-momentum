# Post-observation 2024–2025 diagnostics, 11 December 2026

The original 2024–2025 evaluation had already been observed before these analyses. It is exploratory, not a pristine holdout. The original freeze and result files remain unmodified. Rule/TSMOM comparisons and fee reruns were added after observation and do not satisfy a requirement for a pre-registered untouched baseline.

`experiments/final_m1_development/posthoc_final_diagnostics.py` reconstructs monthly predictions using the selected data and existing final engine. It refuses to continue unless the 2024 and 2025 fitted-model and training-data hashes match the original evaluation receipt and the 5 bps LightGBM NAV and trade sequence match the original. It then runs Rule (positive 252-to-21 momentum) and TSMOM (positive full 252-session momentum) with the same top-5 cap, 63-day liquidity, C risk engine, cash, dividend and 5 bps assumptions. It also runs a separate cost-sensitive account at each fee for LightGBM, Rule, SPY and equal-weight; cash and fills can change. Model predictions and parameters stay fixed.

| Account | Total return | CAGR | Net Sharpe | Max drawdown | Mean exposure |
|---|---:|---:|---:|---:|---:|
| LightGBM + C | 29.76% | 13.86% | 1.09 | −11.18% | 88.01% |
| Rule + C, post-hoc | 9.32% | 4.54% | 0.52 | −13.85% | 37.04% |
| TSMOM + C, post-hoc | 8.47% | 4.13% | 0.44 | −13.90% | 45.48% |
| SPY buy-and-hold | 47.01% | 21.17% | 1.29 | −18.40% | 98.14% |
| Equal-weight 20 | 32.77% | 15.17% | 1.04 | −17.93% | 97.90% |

Reconstructed evaluation signal IC is the monthly cross-sectional Spearman correlation with the next execution-aligned gross return. The 23 completed months give LightGBM 0.064 (Newey–West 95% interval −0.034 to 0.162), Rule 0.029 (−0.090 to 0.147), TSMOM 0.037 (−0.084 to 0.158), Bartlett lag 3. The interval includes zero for each; this is not selection-adjusted. The final incomplete monthly label would need 2026 prices and is excluded.

Eight cost points 0, 5, 10, 15, 25, 50, 100, 200 bps were evaluated for all four accounts. Additional simulations bracket LightGBM zero total profit relative to its initial $100,000 at 109.375–110.9375 bps. This is not the cost at which LightGBM matches a passive benchmark and is not guaranteed unique because position sizes, risk and fills change discretely. It is not an empirical broker quote.

The reconstructed 2025 model and training hashes match the original receipt; this is a reconstruction, not a recovered originally saved model file. Training split gain is not causal or out-of-sample attribution. Yahoo vintage, universe selection, volume and dividend units remain incompletely verified. There is no independent Windows rerun. All data and analyses remain unsuitable for a pristine-holdout claim.

## Reproducing, with already-authorized local inputs

Install the project environment, supply the exact original selected panel and Yahoo evaluation snapshot plus their receipts and manifest, and create a local JSON argument mapping `dev_panel`, `manifest`, `amendment`, `download_receipt`, `vendor_raw`, `evaluation_receipt`, `evaluation_dir` to absolute paths. The panel and vendor CSV hashes must match the original receipts. Then run:

```bash
python experiments/final_m1_development/posthoc_final_diagnostics.py --inputs /path/to/local-inputs.json --output /path/to/new-posthoc-output
python experiments/final_m1_development/verify_posthoc_diagnostics.py /path/to/new-posthoc-output results/final_evaluation_20261210/evaluation_receipt.json
```

The output path must not already exist. This intentionally does not download source data or overwrite the original evaluation. It reuses the observed 2024–2025 period; record every later run as post-observation. Saved derived results and reconstructed model files are in `results/final_posthoc_20261211/`. The verification above passed on the original Mac environment and checks output hashes, both model hashes, model/benchmark 5 bps receipts, completed-label dates and IC means, account identities, fees and zero-profit endpoints. It does not independently verify source truth, recover a sealed sample or resolve cross-platform differences.
