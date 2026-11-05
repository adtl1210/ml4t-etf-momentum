# SECTION 4: LABELS, FEATURES AND TRIAGE

The label matches the fill exactly, all 15 fixed features are shown with their gates, and none survives multiple-testing correction on the first training window. Evidence: `notebooks/03_labels_features.ipynb`, `notebooks/04_triage.ipynb`, run log rows R0001, R0031 and R0032.

## 4.1 Label and effective sample

The label is a continuous total return from the open after one month-end decision to the open after the next decision, with distributions added on ex-dates and cash earning 0%. The backtest fills at the same opens, so the label and the fill use one price convention. The last usable development decision is 2023-10-31, because later labels would need 2024 prices.

Labels do not overlap, so there are 201 monthly decisions (130 in validation, 2013–2023). The binding limit is the cross-section: average pairwise label correlation is 0.18, equivalent to about 2.9 independent ETFs per month. SPY–QQQ and IEF–TLT correlate above 0.9. Monthly ICs from five names are noisy, so inference uses their time series with Newey-West errors (lag 3).

## 4.2 Feature hypotheses

The set of 15 features was fixed before the v3 run and is not pruned by results. Each uses daily total returns known at the decision close.

| Feature | Role | Driver hypothesis | Lookback | Representation | Failure mode |
|---|---|---|---|---|---|
| mom_21 | Signal | One-month flow continuation | 21 | Return | Short-term reversal |
| mom_63 | Signal | Quarterly allocation flows | 63 | Return | Regime turn |
| mom_126 | Signal | Half-year underreaction | 126 | Return | Crowded reversal |
| mom_252_skip21 | Signal (Rule) | 12-1 momentum | 252, skip 21 | Return | Momentum crash |
| mom_126_vol | Signal | Trend per unit of risk | 126 / 63 | Return ÷ volatility | Low-vol dominance |
| rev_5 | Signal | One-week overreaction reverses | 5 | −Return | News persists |
| dist_ma200 | Signal | Above trend means uptrend | 200 | % distance | Whipsaw |
| rvol_21 | State | Short-term risk | 21 | Annualised std | Volatility premium |
| rvol_63 | State | Medium-term risk | 63 | Annualised std | Volatility premium |
| rvol_ratio_21_63 | State | Rising risk warns of stress | 21 / 63 | Ratio | Spikes revert |
| mdd_63 | State | Deep drawdowns persist | 63 | % below high | V-shaped recovery |
| beta_spy_126 | State | Risk-on exposure | 126 | Slope on SPY | Correlation shift |
| corr_spy_tlt_63 | State (market) | Which hedge works | 63 | Correlation | 2022 joint selloff |
| spy_rvol_pct | State (market) | High volatility weakens momentum | Expanding | Percentile | Volatility stays high |
| cs_rank_mom_126 | Signal | Relative trend | 126 | Cross-sectional rank | Five-name granularity |

Four pairs have |ρ| > 0.8 (`mom_126` with `mom_126_vol` and with `dist_ma200`; `mom_126_vol` with `dist_ma200`; `rvol_21` with `rvol_63`). They are reported rather than removed, so individual SHAP values and coefficients should be read with care.

## 4.3 Triage report

All gates use the first inner training window only: 32 monthly decisions, 2007-02-28 to 2009-09-30. Validation and holdout data are not used. Labels are advisory and were assigned after seeing the gates; the fixed set is retained regardless. Gate 2's IC and Gate 5's BH reproduce M1's table exactly.

| Feature | Mean IC [95% HAC] | BH p | Placebo IC | Spread (bp) | Rank autocorr. | Label |
|---|---|---|---|---|---|---|
| mom_21 | 0.041 [−0.148, 0.229] | 0.97 | −0.003 | 180 | 0.07 | REVISE |
| mom_63 | 0.028 [−0.165, 0.221] | 0.97 | 0.042 | 148 | 0.59 | REVISE |
| mom_126 | 0.106 [−0.062, 0.274] | 0.93 | −0.039 | 87 | 0.71 | REVISE |
| mom_252_skip21 | 0.003 [−0.164, 0.170] | 0.97 | −0.100 | 39 | 0.82 | REVISE |
| mom_126_vol | 0.031 [−0.125, 0.188] | 0.97 | −0.068 | 69 | 0.69 | REVISE |
| rev_5 | −0.006 [−0.197, 0.184] | 0.97 | 0.132 | −3 | 0.09 | STOP |
| dist_ma200 | 0.041 [−0.147, 0.228] | 0.97 | 0.071 | 110 | 0.75 | REVISE |
| rvol_21 | 0.109 [−0.105, 0.324] | 0.95 | 0.023 | 106 | 0.88 | REVISE |
| rvol_63 | 0.019 [−0.179, 0.217] | 0.97 | −0.023 | −102 | 0.95 | REVISE |
| rvol_ratio_21_63 | 0.191 [0.014, 0.368] | 0.45 | −0.081 | 177 | −0.02 | REVISE |
| mdd_63 | −0.029 [−0.227, 0.169] | 0.97 | −0.087 | 43 | 0.49 | REVISE |
| beta_spy_126 | 0.100 [−0.117, 0.317] | 0.95 | 0.071 | 10 | 0.96 | STOP |
| corr_spy_tlt_63 | Undefined | — | — | — | — | REVISE |
| spy_rvol_pct | Undefined | — | — | — | — | REVISE |
| cs_rank_mom_126 | 0.106 [−0.062, 0.274] | 0.93 | −0.039 | 87 | 0.71 | REVISE |

Spread is mean next-month return of the highest-ranked minus the lowest-ranked ETF; the cost test is |spread| ≥ 20 bp (2 × the 10 bp round trip). STOP means it fails that test. PROCEED would need a BH-significant IC; none of the 13 features with a defined IC qualifies. Rank-bucket returns were monotone for none, and IC decay at 2–3 months is in notebook 04. The two market-state features take one value per date, so their cross-sectional IC is undefined (M1's table prints 0.000). `cs_rank_mom_126` duplicates `mom_126` for ranking. The Rule's own score has almost no IC in this crisis window.

## 4.4 Mechanism plausibility (top three features)

![w=3.3](results/figures/dag_top3.png)

Market regime is a confounder, so we control for it. Flows are a mediator, so we do not. The 2026 menu is a collider, which we condition on by construction; that is the disclosed universe FAIL.

| Feature | IC | Placebo IC | IC controlling beta | IC high vol (24 months) | IC mid vol (7 months) |
|---|---|---|---|---|---|
| mom_252_skip21 | 0.003 | −0.100 | 0.079 | −0.058 | 0.200 |
| mom_126 | 0.106 | −0.039 | 0.042 | 0.079 | 0.171 |
| rvol_ratio_21_63 | 0.191 | −0.081 | 0.040 | 0.229 | 0.214 |

The one-month placebo does not reproduce the IC of `mom_126` or `rvol_ratio_21_63`; `mom_252_skip21` has almost no IC to test. Controlling for beta cuts those two ICs by more than half, so market exposure explains much of their association. Only one low-volatility month exists here, so the regime check is weak. Event-time alignment does not apply.

## 4.5 What could break this

- **Low power.** 32 months and about three effective names per month can detect only a large edge, so "no feature survives BH" is weak evidence of absence.
- **Crisis-dominated window.** The triage years 2007–2009 may not represent 2013–2023; 24 of 32 months fall in the high-volatility tercile.
- **Labels after the fact.** The PROCEED/REVISE/STOP rule was written after seeing the gates and cannot serve as confirmation. Two STOP features stay in the set, as committed.
- **Unobserved mediator.** Fund flows are not measured, so the DAG's central path remains a hypothesis rather than a tested channel.
