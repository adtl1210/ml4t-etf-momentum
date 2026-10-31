# SECTION 1: HYPOTHESIS AND SOURCES OF EDGE

> **Timing and correction note (31 October 2026).** The first version of this section (M3, committed 30 October 2026 23:21 +08:00) was written *after* M1's v3 development run (receipt recorded 30 October 2026 01:44 UTC). It is therefore **not a pre-registration**, and the earlier ledger entry "Trial 00 — Pre-registration freeze" is withdrawn: no freeze exists yet (freeze happens only after the reproduction checks, before the single holdout evaluation). The model-selection rule in §1.4 is the one M1 recorded with the revised protocol before the v3 replay (M1 records it as commit `e75f432`, see `configs/executed_protocol_e75f432.json` on branch `m1/outcomes-20261030`); this section restates it instead of introducing a different rule. Changes in this revision: mechanism shortened to two sentences with the counterparty named; daily IC corrected to monthly IC; "taxes" removed (not modelled); selection rule aligned with M1. Revised by M2 at the team's request; M3 to review.

## 1.1 Entry point and mechanism

The project follows the **mechanism-first** entry point recommended for the midterm (ML4T Ch. 1, Fig. 1.3): an economic rationale fixes the search space (five ETFs, a fixed set of 15 features with stated driver hypotheses, a rule baseline derived from the mechanism) and states in advance what should break.

**Mechanism (two sentences).** Cross-asset ETF momentum persists because investors underreact to news and institutional allocation flows rebalance gradually, so recent winners keep attracting capital for weeks; the other side of the trade is slow-moving or rule-constrained capital (periodic rebalancers, investors anchored to old prices) that trades for reasons unrelated to near-term returns. The effect should break in high-volatility reversals (momentum crashes), which is why exposure is halved when SPY's 21-session volatility exceeds the 80th percentile of its training-window distribution.

## 1.2 Sources of edge (ML4T Table 6.1)

1. **Flow predictability** — recurrent, rule-based rebalancing and gradual institutional allocation create persistent price pressure in the leading asset classes.
2. **Risk compensation** — part of the momentum premium pays for crash risk that capital- or risk-constrained participants avoid in market stress; the volatility gate deliberately gives up some of this premium to limit drawdowns.

## 1.3 Falsification criteria

The hypothesis is rejected if any of the following holds:

1. **No predictive power:** the 95% Newey-West (HAC) confidence interval of the **monthly** cross-sectional Spearman IC spans zero in validation (2013–2023) and in the holdout (2024–2025).
2. **Uneconomic after costs:** net Sharpe ratio ≤ 0 after the 5 bps per-leg cost, or break-even cost below 10 bps per leg.
3. **Out-of-sample decay:** holdout net Sharpe falls by more than 50% relative to validation, or turns negative.

## 1.4 Model selection rule (as recorded by M1 before the v3 replay)

The **Rule baseline** (top two ETFs by positive 12-1 momentum, 50% each, remainder in cash) is the default. Ridge or LightGBM is eligible to replace it only if **all** of the following hold on the validation folds:

1. the lower bound of the paired 95% HAC confidence interval of the monthly IC difference versus the Rule is **positive**;
2. its net Sharpe ratio is **at least 0.05 higher** than the Rule's;
3. its total net return is **positive**.

If both ML models qualify, the one with lower turnover is chosen; Ridge breaks a remaining tie. These are operational selection conditions, not family-wise significance guarantees. All models and variants are reported regardless of which is selected. The holdout is never used for selection or tuning.

## 1.5 Research ledger

Every run is recorded in `results/run_log.csv` immediately after it finishes (git commit, data hash, setup hash, result) and summarised in `results/research_ledger.md`. Bug fixes are not trials; any change to parameters, features or model choice made after seeing validation results is a new trial. The holdout (2024–2025) stays sealed until the freeze and is evaluated exactly once.

## 1.6 Primary references

1. Jegadeesh, N., & Titman, S. (1993). Returns to buying winners and selling losers: Implications for stock market efficiency. *Journal of Finance*, 48(1), 65–91.
2. Moskowitz, T. J., Ooi, Y. H., & Pedersen, L. H. (2012). Time series momentum. *Journal of Financial Economics*, 104(2), 228–250.
3. Daniel, K., & Moskowitz, T. J. (2016). Momentum crashes. *Journal of Financial Economics*, 122(2), 221–247.
4. Barroso, P., & Santa-Clara, P. (2015). Momentum has its moments. *Journal of Financial Economics*, 116(1), 111–120.
5. Moreira, A., & Muir, T. (2017). Volatility-managed portfolios. *Journal of Finance*, 72(4), 1611–1644.

## 1.7 What could break this

1. Regime shifts faster than the 21-session volatility window: the gate reacts after the first losses of a crash.
2. Costs above the 10 bps break-even per leg, e.g. wider spreads at the open auction in stress.
3. The five-ETF menu was chosen with 2026 hindsight (point-in-time universe = FAIL, disclosed), so absolute returns are likely biased upward; Rule-versus-ML comparisons share the menu and are less affected.
4. With only five assets, the monthly cross-sectional IC is very noisy; a true but small edge may not be distinguishable from zero.
