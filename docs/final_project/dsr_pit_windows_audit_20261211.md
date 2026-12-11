# DSR, data timing and Windows audit — 11 December 2026

## DSR sensitivity, not an official DSR

The observed v2 development comparison covers 2013-01-31 to 2023-11-30 and 2,727 daily returns. Its four recorded portfolio Sharpe values are Rule 0.623, TSMOM 0.472, Ridge 0.263 and LightGBM 0.871 on an annualized sqrt(252) basis. LightGBM was selected after development outputs were seen. The 20-ETF v2 development accounts use annually selected risk A/B/C and differ from fixed-C 2024–2025; these results are not a holdout measurement.

We implement the published [Bailey–López de Prado DSR equations](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf) with daily Sharpe units, unbiased sample skewness and Pearson (not excess) kurtosis, and the sample standard deviation of these four observed daily Sharpe estimates. The formula test reproduces the paper's numerical example. The search consists of many correlated, partially recorded decisions; four candidates are not a complete inventory and their variance is an unstable partial proxy.

| Hypothetical effective independent N | Illustrative probability | Interpretation |
|---:|---:|---|
| 1 | 0.9975 | PSR against zero; no search correction |
| 4 | 0.9739 | DSR-style sensitivity under the stated assumptions |
| 10 | 0.9345 | Same |
| 33 | 0.8567 | Same |
| 100 | 0.7643 | Same |

The N values are scenarios, not counts established by evidence. The approximation assumes independent trials with a normal zero-centered Sharpe distribution; serial dependence of daily returns is not corrected by the standard formula, and the small N approximation itself can be weak. These probabilities are not the probability of future profits. Since the real trial population, dependence structure and search variance are unknown, **the project's official DSR remains N/A**. See `results/crossplatform_fixed_inputs_20261211/dsr_sensitivity.json` and `trial_inventory_limitations_20261211.md`.

## Data timing: what was and was not checked

| Element | Evidence | Remaining limitation |
|---|---|---|
| Monthly feature code | Nine decision-close prefix checks from 2010-12-31 to 2025-11-28; all 20 × 20 feature values at each cutoff exactly match the same full loaded snapshot | This cannot detect a vendor's retrospective restatement or adjustment already embedded in both inputs. Nine dates are a sample, not exhaustive proof. |
| Labels and folds | Monthly next-open endpoints; annual fit receipts require label end strictly before decision; prior 80-row label and 11-fold checks documented | Accounting, dividends and source publication must still be verified independently. |
| Universe | Current list of 20 ETFs and structural completeness | Roster chosen retrospectively; no point-in-time eligibility history for the decision process or delisted candidates. |
| Corporate actions | Six reported evaluation splits matched issuer event notices; selected prices reviewed; QQQ 2020 correction recorded | Price, volume, dividend units, completeness and historical announcement/vintage availability are not fully certified. Future split-adjusted units may embed later information. |
| Dividends | Claims appear in NAV; primary buying power excludes claims for all accounts | Ex-dates and amounts still need independent coverage; pay dates generally missing, and no historical timestamp proof for each event. |
| Overall | Causal code and timestamp checks are useful | Full PIT **not established**. A vendor snapshot captured as-of each date or equivalent dated raw data and contemporaneous corporate-action and universe records is necessary. |

`build_crossplatform_fixture.py` uses the same already-opened snapshots and the hash-matched original model fits to produce the sampled prefix audit and 480 derived feature vectors. Its comparisons show no future-row dependence at those sampled dates **given the same retrospective source snapshot**. It does not certify source truth or prevent survivorship bias.

## Windows test contract

`verify_crossplatform_fixed_inputs.py` reconstructs each float from an IEEE-754 hexadecimal string, verifies the 2024/2025 model file hashes against the original evaluation receipts, computes 480 LightGBM predictions at 24 decision dates and compares them to the original Mac reference (`atol=1e-10`, `rtol=1e-9`). It also requires identical selected ETF sets under the fixed eligibility threshold. This isolates inference from CSV float parsing and model refitting; it does not rerun Yahoo acquisition, feature engineering, model training, account positions, execution or the full NAV. The original 2024–2025 sample has already been observed.

A same-Mac run passes all 480 predictions and all 24 selections with zero maximum absolute difference. A Windows GitHub Actions job is specified on the `audit/dsr-pit-windows-20261211` branch; consult the job receipt before stating a Windows result. Synthetic account and formula tests are separately run on Windows and are not tests on real-market prices.

### Observed Windows run

[GitHub Actions run 48700509230](https://github.com/adtl1210/ml4t-etf-momentum/actions/runs/48700509230), commit `943f9d9031e7f979036f32f690a4bae45de29b4f`, completed successfully on Windows Server 2025 x64 (Python 3.13.17, LightGBM 4.6.0, NumPy 2.3.5, pandas 2.2.3). All 480 predictions and 24 selected sets matched the Mac reference; maximum absolute difference reported was 0. The four DSR formula and twelve synthetic accounting/data/runner tests passed (16 total). `results/crossplatform_fixed_inputs_20261211/windows_fixed_input_comparison.json` is derived from the job's logged comparison JSON; the original job artifact is available from the run (subject to GitHub artifact retention).

The [first Windows run](https://github.com/adtl1210/ml4t-etf-momentum/actions/runs/48700143388) failed before prediction: checkout line-ending conversion changed the SHA-256 of the text model. The repo's `.gitattributes` now preserves those two model files as exact bytes. The successful second run demonstrates the model-byte and inference issue in this specific setup; it does not establish that this was the cause of the earlier real-data Windows–Mac model-selection divergence. Full real-data data ingestion, feature engineering, model training, trades and NAV were not independently rerun on Windows, and no independent human approval is claimed.
