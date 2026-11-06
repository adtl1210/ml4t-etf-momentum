# Development default-engine replay plan

Recorded before execution: 2026-11-06 06:20:58 UTC.

Purpose: verify that the optional previous-close seed and final-open liquidation controls preserve the existing M1 development behavior when both use their original defaults. Use the hash-matched 2006–2023 snapshot and unchanged reference `results/m1_v3`. Run in a separate local clone with a new output folder; retain environment, commands, input hashes, exit codes and the strict 63-CSV comparison.

This repeats 187 Ridge inner fits, 44 LightGBM Optuna trials, 22 final model fits and dependent portfolio/cost analyses. It occurs after development outcomes and is a regression/reproducibility diagnostic, not preregistration, model selection, a freeze or an independent-person signoff. No 2024–2025 data or holdout evaluation are permitted. The original protocol, results and historical ledger entries must not be rewritten.
