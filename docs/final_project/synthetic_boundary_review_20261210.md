# Synthetic two-year account boundary review — 10 December 2026

**Classification: fabricated fixture only. No actual 2024–2025 prices, features, model predictions, NAV or performance were accessed. This is not an executable holdout runner.**

Two built-in fixture scenarios use a USD 100,000 starting account, five fictitious assets, fabricated prices, fabricated distributions, monthly decisions and calendar dates through 31 December 2025. Any changed bars, decision map or market signals are rejected; no data files are read. The scenarios are not forecasts or evidence of real strategy performance.

The normal fixture begins with cash at the 29 December 2023 close, first buys at the next session open, retains account and receivable state across the year boundary, adds invented dividend claims to NAV without adding them to buying power, and marks the final close without forced liquidation. The synthetic crash produces a greater-than-20% NAV loss and permanently activates the hard stop; eligible holdings sell at subsequent opens and a recently acquired lot sells later under the conservative settlement convention. No buys occur after the stop.

For causality, earlier NAV and fills are numerically identical between the normal and future-crash fixtures. The comparison intentionally ignores DataFrame dtype: constructing a full output frame changes the inferred receivables column from integer to float when later trades exist, even though the earlier values agree exactly. This is a serialization/type issue, not proof that all causal paths or cross-platform reproducibility are resolved.

On this Mac, 39 development/synthetic tests and 23 risk/recovery tests passed. A first future-invariance assertion failed only on that inferred dtype difference; it was corrected to compare exact values while ignoring dtype. Earlier development code, locked model, results and setup were not changed. These checks are not independent, a live-broker simulation, or evidence of the true calendar and data in the holdout.

Remaining gates: independent or transparently qualified reproducibility; review of actual source vintage, ETF share/split and distribution units; real 2024–2025 input availability and settlement calendar; a separately reviewed holdout-capable engine and accounting/terminal boundary; explicit configuration freeze and evidence of what was previously observed. The user reported personally not seeing strategy NAV/performance in 2024–2025, but other/raw-data exposure remains uncertain. Holdout remains sealed.
