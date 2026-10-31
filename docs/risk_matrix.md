# RISK MANAGEMENT MATRIX & KILL-SWITCH LADDER

---

## 1. SEVEN-FACTOR RISK TAXONOMY & CONTROL MATRIX

| Risk Class | Risk Proxy / Indicator | Control Mechanism | Monitoring Cadence & Threshold | Operational Action on Breach |
| :--- | :--- | :--- | :--- | :--- |
| **1. Market Risk** | Portfolio Rolling Volatility (21-day annualized) & SPY Realized Volatility | **Volatility Gate**: Systematic position scaling (reduce exposure by 50% when SPY 21-day vol > 80th historical percentile). | Daily calculation, enforced at monthly rebalance. | Automatically scale asset weights to 50% target exposure; allocate remaining 50% to Cash. |
| **2. Factor Risk** | Cross-sectional Momentum Reversal & Tail Crash Probability | **Asset Class Diversity**: Constrained universe spanning Equities (SPY, QQQ), Fixed Income (IEF, TLT), and Commodities (GLD). Top-2 selection rule. | Monthly rebalance check. | Disallow >50% concentration in a single ETF sub-class if momentum spread turns negative (<0). |
| **3. Leverage Risk** | Gross Exposure & Margin Utilization | **Zero-Leverage Constraint**: Strategy operates strictly long-only with 100% maximum gross leverage ($1.0\times$). No margin borrowing. | Real-time / Daily pre-trade check. | Hard block on any order entry that exceeds total portfolio Net Asset Value ($NAV$). |
| **4. Concentration Risk** | Maximum Single-Asset Weight & Effective N | **Equal-Weight Cap**: Equal weighting across selected Top-2 momentum ETFs (max 50% per asset). Cash buffer (100% cash if 0 assets pass momentum filter). | Monthly rebalance. | Rebalance position weights back to exactly 50/50 target allocations. |
| **5. Liquidity Risk** | Bid-Ask Spread & Average Daily Volume (ADV) Participation | **Ultra-Liquid Universe Only**: Restricted to top-tier ETFs (SPY, QQQ, IEF, TLT, GLD) with ADV > $500M and spread < 2 bps. | Pre-trade monthly verification. | Halve order execution rate if single-day trade volume exceeds 1% of ETF ADV. |
| **6. Model / Alpha Decay Risk** | Spearman Rank IC (Rolling 12-month) & Out-of-Sample Sharpe Ratio Decay |Falsification Criteria Compliance: Continuous monitoring against baseline performance. The criteria is triggered if the lower bound of the 95% confidence interval for the change in Information Coefficient is less than or equal to 0, or if the Sharpe ratio decay exceeds 50%.| Quarterly / Post-validation split audit. | Freeze model weights, fall back to non-ML Top-2 Rule Baseline, trigger strategy review. |
| **7. Operational & Execution Risk** | Execution Frictions (Slippage + Commission) & Fill Lag | **Friction Ceiling**: Max allowable total friction set to 10 bps/leg (baseline assumed at 5 bps/leg). | Trade-by-trade post-fill audit. | Switch execution from Market-on-Open (MOO) to TWAP/VWAP algorithmic execution if slippage > 8 bps/leg. |

---

## 2. DRAWDOWN ESCALATION & AUTOMATIC KILL-SWITCH LADDER

The strategy enforces a four-tier automatic escalation protocol based on Peak-to-Trough Portfolio Drawdown ($DD_t = \frac{NAV_t - \max_{s \le t} NAV_s}{\max_{s \le t} NAV_s}$):

```
       Drawdown Level              Action Required                     Responsible Party
  +-----------------------+----------------------------------+------------------------------------+
  | Level 1: DD >= 5.0%   | Warning & Daily Metric Audit     | M3 (Log) + M1 (Monitor)            |
  | Level 2: DD >= 10.0%  | 50% Position Size Reduction      | M1 (Execution System)              |
  | Level 3: DD >= 15.0%  | 100% Cash Liquidation & Freeze   | M1 (System) + Whole Team Review    |
  | Level 4: DD >= 20.0%  | HARD KILL-SWITCH (Strategy Exit) | Full Team & Professor Consultation |
  +-----------------------+----------------------------------+------------------------------------+
```

### Tier Specifications:

#### Level 1: Early Warning Trigger ($DD \ge 5.0\%$)
* **Condition:** Portfolio peak-to-trough drawdown reaches or exceeds 5.0%.
* **Automatic Action:** No position liquidation. Increase monitoring frequency from monthly to daily. Trigger an automated audit of rolling 21-day SPY volatility and execution slippage logs.
* **Governance:** M3 logs alert in `results/research_ledger.md`; M1 verifies model data feeds for latent calculation bugs.

#### Level 2: De-risking Escalation ($DD \ge 10.0\%$)
* **Condition:** Portfolio peak-to-trough drawdown reaches or exceeds 10.0%.
* **Automatic Action:** Mandatory 50% position size reduction across all active ETF holdings. Reallocate freed capital immediately to Cash / Risk-Free Treasury Bills.
* **Governance:** M1 executes order reduction at next available market open. M2 re-verifies point-in-time price feeds and corporate action adjustments.

#### Level 3: Tactical Trading Pause ($DD \ge 15.0\%$)
* **Condition:** Portfolio peak-to-trough drawdown reaches or exceeds 15.0%.
* **Automatic Action:** 100% position liquidation to Cash. Block all new signal execution for a minimum of 30 trading days.
* **Governance:** Strategy enters "Quarantine State". Whole team convenes within 24 hours to conduct structural failure triage (evaluating regime shift vs. execution friction explosion).

#### Level 4: Hard Kill-Switch & Strategy Retirement ($DD \ge 20.0\%$)
* **Condition:** Portfolio peak-to-trough drawdown reaches or exceeds 20.0% (violating structural safety bounds).
* **Automatic Action:** Permanent deactivation of live/shadow trading pipeline. Reallocate 100% capital to Cash.
* **Governance:** Complete strategy retirement. M3 prepares post-mortem audit report for Section 8 ("What Could Break This") of the midterm empirical report.

---
