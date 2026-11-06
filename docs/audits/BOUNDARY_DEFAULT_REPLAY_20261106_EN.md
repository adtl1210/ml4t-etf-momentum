# Default account-engine regression replay

Recorded 2026-11-06 06:24:56 UTC. The execution plan was committed in local commit `08b430a390e8280b450a096a67174c3817132553` before this run. That is a local Git object; a later GitHub publication does not preserve or independently certify its commit history. This is a post-result development regression check, not preregistration, freeze, model selection, or an independent-person validation.

A fresh **local clone** used the same operator and Mac/Python environment as M1, with all five frozen development CSV hashes, panel SHA-256 and executed setup SHA-256 matching the M1 receipt. Optional `seed_previous_close` and `liquidate_at_end` remained at their original development defaults. The reference inputs, outputs and 2024–2025 holdout were not changed or read.

- Process exit: **0**; strict comparison exit: **0**; **63/63** CSV files match exactly.
- Candidate: Rule; holdout evaluations: 0.
- This repeated 187 Ridge inner fits, 44 Optuna trials, 22 final model fits and dependent portfolio/cost analyses under the same reference protocol. These are dependent diagnostics, not additional independent trials.
- `results/repro_boundary_default_20261106/comparison.json`, `environment.json`, `stdout.txt`, `stderr.txt` and `receipt.json` preserve execution evidence. M4/M5 independent checks and the Linux LightGBM discrepancy remain open.

The selected future boundary choices were also tested on fake 2018–2020 dates: a fresh $100,000 account with explicitly verified prior-session close can trade on its first open, and an opt-in final-close valuation does not force an end-of-window sale. The tests use a synthetic weekday calendar; 2023-12-29, 2024-01-02 and 2025-12-31 were checked separately as XNYS calendar metadata only.
