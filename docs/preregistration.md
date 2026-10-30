# SECTION 1: HYPOTHESIS AND ECONOMIC MECHANISM

## 1.1 Research Entry Point & Economic Mechanism
This project adopts a Mechanism-First entry point (ML4T Ch. 1, Fig. 1.3), establishing structural constraints before ML deployment. The ETF Momentum strategy exploits return persistence driven by investor underreaction and gradual capital realignments. However, momentum is prone to severe "momentum crashes" during high-volatility regime shifts, requiring a Volatility Gate to systematically scale down position exposure and preserve capital.

## 1.2 Sources of Edge
Per ML4T Ch. 6 (Table 6.1), excess returns originate from:
1. Predictable Flows (recurrent price pressure from rule-based index rebalancing and institutional allocation); and
2. Risk Compensation (risk premium earned for absorbing tail/crash risk that capital-constrained participants avoid during market stress).

## 1.3 Falsification Criteria
The hypothesis is falsified if:
1. 95% HAC CI of daily Spearman Rank IC spans zero across validation (2013-2023) and holdout (2024-2025);
2. Net Sharpe Ratio $\le 0$ after frictions or break-even cost < 10 bps/leg; or
3. Sealed holdout Net Sharpe decays > 50% vs. validation or turns negative.

## 1.4 Model Deployment Selection Criteria
A complex ML model (Ridge/LightGBM) is promoted over the non-ML Rule Baseline (Top-2 Momentum) only if:
1. Paired 95% HAC CI of IC difference strictly excludes zero ($\text{CI}_{95\%}(\Delta\text{IC}) > 0$);
2. Net Sharpe Ratio strictly exceeds the Rule baseline ($\text{Net Sharpe}_{\text{ML}} > \text{Net Sharpe}_{\text{Rule}}$); and
3. Increased turnover cost does not erode gross alpha gains.

## 1.5 Pre-Registration & Research Ledger
Holdout (2024-2025) is strictly sealed until final evaluation. Code fixes are not trials; any adaptive parameter or feature change driven by validation performance is logged as a new trial in `results/run_log.csv`.

## 1.6 Primary References
- Jegadeesh & Titman (1993) J. Finance - Cross-sectional momentum.
- Moskowitz et al. (2012) J. Fin. Econ. - Time series momentum.
- Daniel & Moskowitz (2016) J. Fin. Econ. - Momentum crashes.
- Barroso & Santa-Clara (2015) J. Fin. Econ. - Volatility scaling.
- Moreira & Muir (2017) J. Finance - Volatility-managed portfolios.

## 1.7 What Could Break This Hypothesis
Failure modes:
1. Macro regime shifts faster than the 21-day Volatility Gate window;
2. Execution frictions exceeding the 10 bps break-even cost threshold; or
3. ML overfitting to calm regimes (2013-2019) causing out-of-sample decay on holdout (2024-2025).