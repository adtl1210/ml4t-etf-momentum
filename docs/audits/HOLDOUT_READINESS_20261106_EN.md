# Holdout readiness and numerical stability — 6 November 2026

**Status: blocked. No 2024–2025 evaluation was run.** The coordinator chose to retain the frozen development snapshot and disclose the two M2-reported missing distributions (QQQ 2020-09-21, TLT 2012-11-01). No data have been patched. This is the coordinator's decision for the current round; source review, pay-date treatment, price/volume vintage and team acceptance remain open.

The coordinator reports that, according to current information, nobody used 2024–2025 data. This is not a substitute for individual attestations or the notebook/cell provenance. The documented request through 2025, indirect adjusted-price information and unknown temporary file remain subject to the exposure audit. Do not describe the holdout as verifiably untouched until the evidence supports it.

## Synthetic technical rehearsal

The coordinator chose a new $100,000 account at evaluation start on 6 November; positions, sale/dividend receivables and risk stage start at zero and the high-water mark starts at $100,000. Risk does not reset across 2024/2025. The coordinator chose the 2023-12-29 close signal, 2024-01-02 first open, and 2025-12-31 close valuation with no forced final-open sale or use of 2026 prices. These dates were checked against XNYS session metadata, not price data. This is not freeze approval.

Synthetic tests fabricate 2018–2020 daily data and FAKE symbols. They check monthly entry/exit and distribution bounds, strict label-end purging and final-period boundaries, cash zero, training-frozen gate, refusal of real holdout calendar dates by development labels, a fresh account and a latched drawdown state across a year boundary. They also cover opt-in prior-close seeding and no forced final-open sale. Separate tests rehearse local create-once and failure/retry behavior on fake directories. They do not read ETF data or open the real holdout. All 43 tests passed on the M1 Mac. A default-development replay from a local clone matched 63/63 CSVs exactly; same operator/machine means it is not independent M4/M5 validation. These are contract checks, **not a real holdout runner or production lock**; `scripts/download_holdout.py` still refuses access.

## Post-result 2014 development diagnostics

Six additional controlled fold-2014 probes were logged before execution. Each repeats 17 Ridge and 4 LightGBM inner fits and two final fits; they are dependent technical diagnostics, not six independent hypotheses or model-selection attempts. A Mac arm64/Python 3.13.13 environment was built with M4's primary library versions, but its operating system, architecture, Python patch level and secondary packages differ from M4's Linux environment.

| 2014 input to identical model-fitting code on the Mac | Trial 1 iteration / inner MAE | Selected trial | First GLD prediction |
|---|---:|---:|---:|
| M1 panel rebuilt in memory, primary M4 package versions | 23 / 0.03180402312517803 | 1 | 0.01601663579708368 |
| Saved M1 monthly CSV, default pandas `high` float parser | 20 / 0.03188248339257998 | 0 | 0.015923224551963225 |
| Same M1 monthly CSV, `round_trip` float parser | 23 / 0.03180402312517803 | 1 | 0.01601663579708368 |
| M4 Linux run02 (reported historical result) | 20 / 0.031882483392580006 | 0 | 0.015923224551963225 |

The same saved M1 CSV, read with two float parsers, differs by at most 2.22e-16 across the training features and 9.72e-17 in target, but the LightGBM selection changes. This establishes sensitivity to very small numerical perturbations. Reading M4's saved monthly CSV using the default parser on the same Mac also reproduces its first prediction and selected trial.

**Limit:** M4's original run built monthly data in memory rather than training from that CSV. Rebuilding M1's raw CSV in the M4-version Mac environment with either parser retained trial 1. Therefore the experiments do not establish the unique cause of M4's original divergence, or justify changing model precision or replacing reference results. Full pipeline agreement and independent reruns remain required.

## Remaining gates

1. M2 traces the earlier notebook/cell and unknown temporary file; each team member documents what they viewed/used. Resolve uncertainty with the professor as appropriate.
2. M2/M3 and the team accept or resolve the frozen data exceptions and provenance limitations, with explicit dated ledger entries.
3. M1 investigates numerical sensitivity; M4/M5 perform independent clean-clone runs with frozen inputs, recorded environments and results. M4 run02 remains NOT PASS; proposed value thresholds are diagnostic, not an approved gate.
4. The team reviews the checklist and records an immutable freeze: chosen candidate, code, data hashes, accounting, risk, annual refitting, boundaries, evaluation metrics and signoff. Do not create a freeze tag until this is true.
5. Implement and test the actual one-time holdout workflow under the approved protocol, including warmup, label availability, right edge, cash, continuous risk, input verification, one-shot and failure handling. Synthetic tests in this change are preparatory only.
6. Only after every gate and the freeze are satisfied, perform and record the single authorized evaluation. If 2024–2025 cannot credibly serve as an independent holdout, agree an alternative with the professor; do not silently treat exposed data as untouched.

Evidence: `docs/audits/HOLDOUT_EXPOSURE_20261106_VI.md`, `results/research_ledger.md`, `results/m1_v3/receipt.json`, M4 run02 and the committed diagnostic summaries. Initial raw/source snapshot, protocol and reference outputs remain unchanged.
