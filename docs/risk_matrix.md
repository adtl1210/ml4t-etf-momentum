# Risk matrix and drawdown controls

Status: development implementation and proposed monitoring; no live trading is authorized by this document. `setup.yaml` and the implemented engine govern the development replay. Sources: `setup.yaml`, `src/etfmom/backtest.py`, `src/etfmom/kill_switch.py`.

| Risk | Proxy | Implemented control | Check and owner |
|---|---|---|---|
| Market | SPY 21-session annualized arithmetic total-return volatility | Training-window 80th percentile, fitted once per outer year; halve targets when exceeded | M1 checks each decision and records the fitted threshold |
| Factor | Momentum ranks and cross-sectional IC | Top two eligible positive scores; cash when fewer qualify; no promise of diversification | M3 reviews monthly IC and concentration; M1 reviews model outputs |
| Leverage | Gross exposure, cash and share quantities | Long-only whole shares; no borrowing; orders limited by available cash | M1 checks daily account invariants and explains violations |
| Concentration | Target and actual maximum name weight | 50% maximum target per ETF; price drift can move actual weights above 50% | M4 reports daily actual exposure; M1 investigates exceptions |
| Liquidity | Trailing 63-session median close times volume; lagged share ADV for fills | Eligibility at least $5m median dollar volume; fills capped at 1% of lagged ADV shares, subject to cash and settlement | M2 audits input units; M1 checks fills; no verified fixed spread claim |
| Model | Paired IC, uncertainty and performance versus Rule | Pre-recorded development selection conditions retain Rule unless ML clears all conditions | M3 tracks decisions; M1 investigates differences without tuning on holdout |
| Operational | Input hashes, execution parity, run logs and reproducibility | Frozen snapshot verification; development logs; restricted dividend receivables; no release before pay-date verification | M2 checks source data, M1/M4/M5 audit runs; M3 records exceptions |

## Implemented drawdown ladder

Drawdown is calculated each day from prior-close NAV and the continuous account high-water mark, including receivables. The state latches and does not reset automatically at year/fold boundaries. M1 implements and checks the engine; M3 records escalation and team decisions.

| Prior-close drawdown | Implemented action |
|---|---|
| ≥5% | Alert; no forced sale solely from this threshold. |
| ≥10% | Halve the allowed investment targets; reduce as permitted by the engine. |
| ≥15% | Prohibit all buys, allow sales and reductions; keep the 10% multiplier. This is not an automatic full liquidation. |
| ≥20% | Cancel buys and persistently request full liquidation; remain in cash thereafter. |

Volatility and drawdown multipliers combine multiplicatively. Actions are requested at the next open subject to tradability, whole shares, settlement, cash and 1%-ADV capacity. The 20% trigger does not guarantee maximum realized drawdown of 20%. Cash interest is zero; no IRX or T-bill input is used. There is no automatic 30-day reset. Any future restart or changed live policy requires a separately documented team decision and is not part of this replay.

The former version contained claims of immediate 15% liquidation, a 30-day reset, T-bill cash and $500m ADV / 2bp eligibility. Those statements did not match the revised setup and were corrected on 6 November 2026; Git retains the earlier version.
