# Development diagnostic: corrected QQQ, restricted dividends, 20 ETFs

Date: 1 December 2026. **Exploratory development run; not frozen, independently reproduced or a final project result.** Prior midterm and first candidate outcomes had been seen. This run follows coordinator decisions recorded on 1 December: correct QQQ 2020-09-21 dividend using archived Nasdaq source in a new snapshot; retain all dividend receivables outside buying power for the primary development comparison; calculate a separate partial-pay-date sensitivity; compare SPY and equal-weight 20 ETF accounts. It does not rewrite old data or results.

## Period and mechanics

Decision close 2013-01-31 through decisions that can execute within 2023; account valuation 2013-02-01 through 2023-12-29. Zero cash rate, USD 100,000 start, per-side cost 5 bps, whole-share orders, sale settlement and capacity from the historical engine. Restricted dividend claims are part of NAV but never available for buying in this primary scenario, including SPY. End holdings are marked at close; no forced sale. Data are Yahoo historical development with the disclosed QQQ correction, unverified historical price/volume vintage, corporate actions and share units; the surviving ETF universe was chosen retrospectively.

Rule20: top five positive 252-to-21 session momentum signals, each target 20%, subject to 63-session liquidity threshold, month-end decision and next-open orders, volatility gate 21-day SPY/q80 fitted using past final-fit block each year. `fixed_latched` uses historical 5/10/15/20 fixed drawdown stages with no restart; it is not the proposed adaptive final policy. `no_drawdown` retains vol gate but drops all drawdown controls including the 20% emergency stop and is a diagnostic only. SPY buys once without risk/vol gate. EqualWeight20 uses a 5% target for each of 20 every month, no risk/vol gate; the coordinator confirmed this benchmark definition on 2 December after the preliminary development result was observed. Both benchmarks use the same trading cost, cash/account and restricted dividend convention, but exposure, caps and management differ.

| Scenario | CAGR | Annualized daily Sharpe | Maximum drawdown | Mean gross exposure |
|---|---:|---:|---:|---:|
| Rule20 fixed latched | 6.71% | 0.787 | 11.60% | 54.82% |
| Rule20 no drawdown overlay | 10.03% | 0.779 | 20.93% | 81.98% |
| SPY buy-and-hold | 12.24% | 0.818 | 30.81% | 93.07% |
| EqualWeight20 monthly | 11.25% | 0.761 | 32.73% | 92.89% |

These are observed development results and do not establish edge or statistical significance. Holding distributions indefinitely deprives each account of dividend reinvestment and is not a realistic total-return benchmark. Equal treatment of this approximation reduces one source of inconsistency but does not make comparisons risk-matched, prove price/volume correctness, or eliminate bias.

## Partial-pay-date sensitivity

`../RULE20_PARTIAL_PAYDATE_DIAGNOSTIC/` releases cash for 115 source-reconciled SPY/QQQ distribution events only; 1,329 of 1,444 dividend events in the full development snapshot have no matched pay dates in the table and remain restricted. Different instruments therefore have different reinvestment opportunities. This is a sensitivity, not a better-balanced primary comparison or a certified broker simulation. Payable dates and sources are historically reconciled, not verified point-in-time announcement vintages. No 2024–2025 prices accessed or evaluated.

## Checks and evidence

`structural_check.json` reports same-operator same-machine checks for date boundaries, top-five, cash/NAV, costs and receivables. Eight synthetic unit tests in the M2 work directory passed; they do not replace an independent clean clone, causal universe/feature audit, corporate-action verification or end-to-end testing. Run scripts, plans with timestamps, data/file hashes, and all account CSVs are retained locally; no public redistribution of source data has been approved. Complete dynamic risk/recovery, Ridge/LightGBM, data provenance, formal protocol/freeze and independent M4/M5 checks remain open.

## 2 December packaging verification

After the coordinator selected monthly equal-weight rebalancing, the experimental scripts were placed under `experiments/final_20261202/` and their project-relative paths adjusted for a clean workspace. The coordinator repeated the staging, QQQ correction, pay-date build and four-scenario run with the **same existing development inputs on the same Mac**, not an independent machine or fresh data download. All 13 account/decision CSVs matched the prior corrected/restricted run byte-for-byte, and the structural checks passed. Original pre-run plan and script hashes are archived under `evidence/`; the relocated scripts differ in paths. This is an internal consistency result, not M4/M5 signoff or a cross-platform test.
