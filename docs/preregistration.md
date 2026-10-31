# Prospective revision record —30 October2026

Owned by M1 for implementation; M3 review remains pending. This record is created after legacy development evidence (21/28 October), not before all results. Protocol/code commit must precede v3 model replay. Holdout2024-2025 remains sealed, and no freeze tag is created here.

Question: do Ridge/LightGBM improve monthly ETF selection over the momentum Rule, after costs? Mechanism: return persistence may help rank this fixed ETF menu; high volatility may impair it. Selected survivor universe is disclosed. Weak or negative findings are acceptable. Do not invert negative forecasts or retune gates after viewing outer evaluation.

Fixed: five ETFs, monthly scheduled-open label, cash0, arithmetic volatility, training-frozen21-session/q80 gate,5bps all-in leg cost, strict latched risk ladder. Liquidity follows M2's63-session median5millionUSD rule. Monthly training rather than daily overlapping21-session samples.24monthly tuning decisions plus12separate calibration decisions. All15M2 features retained; initial-train triage is descriptive, no adaptive deletion. Ridge17alphas; LightGBM4Optuna trials/year,44total; inner MAE only. All comparators use positive scores, at most2targets50%each, remainder cash.

Model selection: default Rule. ML eligible only if paired monthlyIC lower95%HAC bound overRule is positive, netSharpe is at least0.05higher thanRule and total return positive. If both qualify, lower turnover then Ridge breaks a tie. These are operational selection conditions, not familywise significance guarantees. Report all models and variants regardless of winner. No holdout-based tuning.

Price/dividend vintage and payable dates remain unresolved. The cash engine therefore restricts gross dividend receivables from buying power throughout the diagnostic. Results are not a certified broker simulation or guaranteed lower bound. M4/M5 independent runs and M3 ledger review are gates before holdout; dates alone do not authorize it.
