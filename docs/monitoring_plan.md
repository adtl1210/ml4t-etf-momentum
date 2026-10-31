# POST-BACKTEST MONITORING & DEPLOYMENT PLAN

**Project:** ETF Momentum Strategy  
**Repo Path:** `docs/monitoring_plan.md`  
**Owner / Maintainers:** M3 (Governance & Monitoring Specification) with M1/M4  

---

## 1. Executive Summary & Governance Scope
This document specifies the post-backtest operational protocol, tracking metrics, drift detection thresholds, and failure attribution rules for the ETF Momentum strategy. The specification ensures that if deployed in shadow or live trading, performance degradation is detected systematically and handled without emotional or unscripted intervention.

---

## 2. Parity Protocol (Backtest vs. Shadow Realization)
Prior to committing real capital, the strategy undergoes a 30-day **Shadow Deployment Phase** to evaluate execution parity.

### 2.1 Parity Tracking Metrics
* **Signal Parity Ratio**: Ratio of shadow-generated target weights to backtest target weights generated from historical EOD inputs. Target: $100\%$ exact match.
* **Execution Realization Ratio**:
  $$\text{Realization Ratio} = \frac{\text{Net Return}_{\text{Shadow}}}{\text{Net Return}_{\text{Backtest}}}$$
  * **Pass Ceiling**: $\ge 0.90$ ($90\%$ realization of backtested alpha after live slippage).
  * **Warning Trigger**: $0.75 \le \text{Realization Ratio} < 0.90$.
  * **Failure Trigger**: $< 0.75$ (investigate execution venue, order timing, and fill assumptions).

---

## 3. Rolling Performance Metrics & Triggers
Strategy health is evaluated continuously over 30-day, 60-day, and 90-day rolling windows.

| Indicator | Target (Normal) | Warning Threshold | Escalation Trigger | Action Required |
| :--- | :--- | :--- | :--- | :--- |
| **Rolling 60d Net Sharpe** | $\ge 0.80$ | $0.20 \le \text{Sharpe} < 0.80$ | $< 0.20$ | Level 2 Position Reduction ($50\%$) |
| **Rolling 30d Spearman IC** | $\ge 0.03$ | $0.00 \le \text{IC} < 0.03$ | $< 0.00$ | Halt ML updates; fall back to Rule Baseline |
| **Max Drawdown** | $< 5\%$ | $5\% \le \text{DD} < 10\%$ | $\ge 10\%$ | Activate Risk Matrix Kill-Switch Ladder |
| **Turnover Multiplier** | $1.0\times - 1.5\times$ | $1.5\times - 2.0\times$ | $> 2.0\times$ | Cap maximum rebalance turnover |
| **Avg Slippage / Leg** | $< 5\text{ bps}$ | $5 - 8\text{ bps}$ | $> 8\text{ bps}$ | Switch execution from MOO to TWAP/VWAP |

---

## 4. Feature & Data Drift Monitoring (PSI Protocol)
To ensure machine learning inputs remain statistically consistent with historical training distribution, the **Population Stability Index (PSI)** is computed monthly across Top-5 predictive features:

$$\text{PSI} = \sum_{i=1}^{k} \left( P_i - Q_i \right) \times \ln\left(\frac{P_i}{Q_i}\right)$$

where $P_i$ represents the actual feature distribution during recent live monitoring, and $Q_i$ represents the baseline training/validation distribution.

### 4.1 Drift Action Ladder
* **Green ($\text{PSI} < 0.10$):** Stable distribution. No intervention required.
* **Yellow ($0.10 \le \text{PSI} \le 0.25$):** Moderate drift detected. Flag feature for review; issue automated warning log.
* **Red ($\text{PSI} > 0.25$):** Severe distributional shift (structural change). Trigger automated model retraining protocol on updated trailing window or revert position sizing to $50\%$.

---

## 5. Strategy Lifecycle Rules
The strategy operates under three explicit operational states:

```
[ Active Deployment ] ---> (Warning / High Friction) ---> [ Paused / Shadow ]
        |                                                        |
        |------------> (Hard Breach / Alpha Decay) -------------> [ Retired / Dead ]
```

1. **Active State:** Normal execution. All performance and drift metrics within target thresholds.
2. **Paused / Tactical Hold State:** Triggered when Max Drawdown breaches $15\%$ or Rolling 30d IC turns negative for 2 consecutive months. Portfolio shifts $100\%$ to Cash/T-Bills for a mandatory 30-day investigation window.
3. **Retired / Decommissioned State:** Triggered if Max Drawdown breaches $20\%$ (Hard Kill-Switch) OR Out-of-Sample Net Sharpe decays by $> 50\%$ persistently post-holdout. Strategy is permanently retired.

---

## 6. Failure Attribution Taxonomy
When strategy underperformance occurs, it is categorized into one of three distinct failure modes:

1. **Implementation / Bug Failure:** Discrepancy between code logic and theoretical design (e.g., timezone misalignments, wrong index composition). Fix code; does not invalidate strategy hypothesis.
2. **Alpha Decay / Structural Shift:** Statistical relationship between momentum indicators and forward returns degrades ($\text{IC} \le 0$). Requires model re-evaluation or strategy retirement.
3. **Friction / Cost Inflation:** Gross alpha remains positive, but execution costs, bid-ask spreads, or market impact exceed the 10 bps break-even threshold. Requires execution venue refinement or lower-frequency rebalancing.

---

## 7. What Could Break This Monitoring Plan
1. **Regime Shifting Faster Than Rolling Window:** A structural flash crash occurring within 1-5 days may trigger drawdowns before 30-day rolling metrics detect statistical decay. *Mitigation:* The daily Volatility Gate and hard daily stop-loss run independently of monthly rolling metrics.
2. **False Retraining Signals from Noise:** High PSI ($>0.25$) caused by temporary market noise could cause unnecessary model retraining. *Mitigation:* Require PSI breach to persist across 2 consecutive monthly cycles before triggering automatic retrain.
