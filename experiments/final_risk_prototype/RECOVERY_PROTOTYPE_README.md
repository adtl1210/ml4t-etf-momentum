# Synthetic recovery-ramp prototype — 2 December 2026

This standalone prototype tests the coordinator's prospective recovery rules on invented dates and signals. It is not connected to the trading account engine, historical Yahoo data, walk-forward calibration or holdout and produces no strategy performance.

When the separate no-buy controller confirms release, a month-end recovery decision starts at 25%; on the next two valid consecutive monthly decisions it advances to 50% and 100%. If the signal is lost, buying is prohibited and the previous target multiplier remains available for ordinary sell logic; when it returns, the ramp restarts at 25%. A renewed no-buy condition returns to waiting and a hard stop blocks purchases. The waiting state returns no recovery target, not a sell-all order. All order sizing, cancellations, settlement, cost and monthly calendar checks belong to the yet-to-be-integrated account engine.

Two policy questions remain pending: whether advancement requires complete fills, and whether normal status resumes after a 100% recovery decision. As an intentional fail-closed development aid, the prototype stops with `FULL_PENDING` and does not decide the second question. Advancing on monthly decisions in this helper is a provisional hypothesis, not an approved end-to-end accounting rule.

On 2 December, `python -m unittest discover -s work/final_risk_prototype -v` produced 14 passing synthetic tests, including four for the new ramp. These tests do not prove feature causality, account execution, robustness to missing market data, proper calibration or cross-platform reproducibility. No market data or holdout were used.
