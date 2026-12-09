# Development audit: return boundaries and risk calibration

**Same operator; exploratory only. No 2024–2025 market data accessed.**

## Metric boundary

Published development receipts append the initial USD 100,000 to a NAV sequence which already begins at USD 100,000. This creates one artificial zero return and annualizes over 2,728 observations rather than 2,727 NAV-to-NAV returns. For benchmarks the initial value is inserted in memory because their saved files begin on 2013-02-01. The same boundary affects all six comparisons. The figures below use NAV-to-NAV returns; earlier receipts and files have not been modified.

| Account | Earlier CAGR | Recomputed CAGR | Earlier Sharpe | Recomputed Sharpe |
|---|---:|---:|---:|---:|
| Rule_skip21 | 6.24480% | 6.24716% | 0.585653 | 0.585760 |
| TSMOM_full252 | 4.57814% | 4.57985% | 0.548338 | 0.548438 |
| Ridge | 1.20585% | 1.20630% | 0.215435 | 0.215474 |
| LightGBM | 9.78897% | 9.79273% | 1.024379 | 1.024568 |
| SPY_buyhold | 11.91973% | 11.92435% | 0.798334 | 0.798480 |
| EqualWeight20_monthly | 10.80659% | 10.81076% | 0.734732 | 0.734867 |

These changes are small and do not resolve data, model or accounting limitations. They are a post-observation correction, not a new strategy result. Any final protocol must predefine the denominator and calculate consistently.

## Risk calibration window

Each A/B/C candidate uses 24 consecutive calendar-month NAV returns. The inner account begins in cash on the first session of the first month, and its first signal is issued at that month end. Thus the first month return is zero; the last month-end signal does not execute within the same 24-month window. This convention was disclosed in each run plan, but is not equivalent to 24 fully invested decision-to-next-decision returns. Risk selection should be reviewed and its intended measurement interval fixed before any final rerun or freeze. Do not silently modify the existing runs.

## Unresolved gates

Final 20-ETF configuration and source snapshot need review; the historical universe is retrospective, dividend/share units and vendor vintage are not fully verified, model and risk selection share the inner validation window, LightGBM cross-platform reproducibility remains unresolved, benchmark/account engine parity is limited, and past 2024–2025 exposure is not fully reconstructed. The account runner rejects 2024+ inputs. No claim of independent review or untouched holdout is made.
