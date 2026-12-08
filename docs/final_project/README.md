# Final project — working status, 2 December 2026

The group's presentation is scheduled for **8 December**, according to the coordinator. This folder contains the preliminary 20-ETF data and Rule baseline work after the midterm; it is not an approved final protocol, new ML result, dynamic risk result or holdout.

- [Member responsibilities and dependencies](team_assignments_en.md)
- [Yahoo data-quality audit and open issues](data_quality_20261201.md)
- [Exploratory development Rule and benchmarks](development_results_20261201.md)
- [Windows / macOS reproducibility diagnosis](windows_macos_diagnostic_vi.md)
- [Development scripts and reproducibility instructions](../../experiments/final_20261202/README.md)
- [Adaptive risk specification — draft](adaptive_risk_draft_en.md)
- [Synthetic risk/recovery prototype](../../experiments/final_risk_prototype/RECOVERY_PROTOTYPE_README.md)
- [M1 recovery decisions and development diagnostics, 2 December](m1_recovery_decisions_20261202.md)

The development baseline uses a fixed latched midterm risk, not the proposed adaptive A/B/C thresholds. The 20 ETFs and their historical inputs are not fully certified PIT; dividend-payable coverage and corporate actions are incomplete; SPY and equal-weight benchmarks use the same restricted-dividend convention but have different exposure. LightGBM differences across environments remain unexplained. No independent M4/M5 final rerun or team freeze is asserted. Holdout 2024–2025 must remain inaccessible until exposure, data, protocol, review, independent checks, freeze and a legitimate one-shot evaluation process are genuinely resolved.

A same-Mac replay from the existing input snapshot on 2 December matched 13/13 exploratory Rule CSVs byte-for-byte. This is not an independent check. The 1 December plan, evidence summaries and 2 December comparison are in [evidence/](evidence/); no provider raw data or full return series are published there.
