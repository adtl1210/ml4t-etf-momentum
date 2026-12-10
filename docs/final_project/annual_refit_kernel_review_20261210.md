# Annual refit kernel review — 2026-12-10

Status: REVIEW PROTOTYPE. Holdout remains sealed and no real 2024–2025 data or performance was read in this work.

The pure in-memory annual kernel fits LightGBM using the existing candidate parameters (minimum child samples 20) and the 20 provided ordered features. It fixes risk candidate C and recalculates the volatility q80 from eligible historical decision months. Only labels ending strictly before the annual decision are eligible. Each eligible decision must contain all 20 symbols. Non-finite infinite features, an incorrect feature contract, and missing eligible observations fail closed. These checks do not establish data provenance or point-in-time correctness.

Synthetic tests modify information after the eligible cutoff and confirm that the fitted predictions and receipt remain identical. A missing symbol and infinite features are rejected. The existing parity tests now load their pay-date engine through a separate test-only package namespace, avoiding an unrelated `etfmom` module already loaded by another test.

Validation on this Mac: `python -m unittest discover -p 'test_*.py'` in `experiments/final_m1_development` passed 53 tests using the local Python 3.13 environment and an explicit local OpenMP library path. This is not an independent cross-platform rerun and does not prove holdout readiness.

Remaining before results: reviewed market-data and corporate-action units including splits; verified as-of feature/label construction and session calendar; a complete real-data, continuous-account runner connecting the annual model and risk state; benchmark parity; freeze and access documentation without invented M3 approval; and reproducible end-to-end tests. Data snapshot provenance and historical PIT limits remain disclosed. Annual refitting means 2024 labels can be used for the 2025 model under the precommitted rule; this is an adaptive walk-forward evaluation, not a single fixed model.
