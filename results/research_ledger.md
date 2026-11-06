# RESEARCH LEDGER & NARRATIVE EXPERIMENT LOG

**Project:** ETF Momentum Top-N + Ridge + LightGBM with Volatility Gate
**Repo path:** `results/research_ledger.md`
**Owner:** M3 (ledger and audit) · technical runs by M1/M2 · this revision by M2 at the team's request (31/10/2026), M3 to review

The structured, machine-written log is `results/run_log.csv` (one row per run, written by `src/etfmom/ledger.py` with git commit, data hash and setup hash). This file is the human narrative of the same history. Nothing here may be back-dated: every entry states when it was written.

---

## Correction notice (31/10/2026)

The first version of this ledger (M3, 30/10/2026 23:59 +08:00) contained an entry "Trial 00 — Initial Setup & Pre-Registration Freeze" with git commit "Initial Freeze". That entry is **withdrawn**:

- it was written after M1's v3 development run (30/10/2026 01:44 UTC), so it is not a pre-registration;
- there is no freeze yet: the freeze is recorded only after independent reproduction (M4/M5) and the freeze meeting, immediately before the single holdout evaluation;
- "Initial Freeze" is not a git commit.

The hypothesis text formerly duplicated here now lives only in `docs/section1_hypothesis.md`, so the two copies cannot drift apart.

---

## Part 1 — Commitments that bind the analysis

| Item | Where it is recorded | Recorded before results? |
|---|---|---|
| Mechanism, sources of edge, falsification criteria | `docs/section1_hypothesis.md` | No — written 30/10 after the v3 run; disclosed |
| Revised protocol (monthly execution-aligned label, cash 0, training-frozen vol21/q80 gate, arithmetic volatility, 5 bps per leg, kill-switch, 11 purged folds) | `setup.yaml` and `configs/executed_protocol_e75f432.json` (branch `m1/outcomes-20261030`) | Yes for the v3 replay, per M1 (protocol commit `e75f432` precedes the replay). Legacy runs of 21/10 and 28/10 had already been observed |
| Model selection rule (Rule default; ML only if paired monthly IC lower 95% HAC bound > 0 **and** net Sharpe ≥ Rule + 0.05 **and** total return > 0; tie → lower turnover → Ridge) | `setup.yaml` (`selection`), M1 `docs/preregistration.md` | Same as above |
| Holdout 2024–2025 sealed, one evaluation | `setup.yaml`; `scripts/download_holdout.py` refuses access | Yes |

---

## Part 2 — Trial narrative log

Template for new entries (write right after recording the run in `results/run_log.csv`):

```markdown
#### Entry [n]: [short title]
- **Written (UTC):** YYYY-MM-DD HH:MM   ← when this entry was written, not when the run happened
- **Run date (UTC):** YYYY-MM-DD
- **Executor:** M1 / M2 / ...
- **Git commit:** [short hash that produced the result]
- **run_log rows:** [R000x–R000y]
- **What changed and why:**
- **Outcome:**
- **Decision / next step:**
```

#### Entry 1: Legacy development runs (superseded design)
- **Written (UTC):** 2026-10-31 (retrospective summary)
- **Run dates:** 2026-10-21 and 2026-10-28
- **Executor:** M1
- **Git commit:** earlier M1/M2 snapshots, retained in M1's history (not on `main`)
- **What changed and why:** first pipeline with a fixed 21-session label (legacy design); a revised Rule run on 28/10.
- **Outcome:** results were observed. They are not the protocol of record and are not relabelled as such.
- **Decision:** replaced by the revised monthly protocol (Entry 3). Counts toward the disclosure that the v3 rules were not set before *all* results.

#### Entry 2: M2 data layer and draft protocol
- **Written (UTC):** 2026-10-31 (retrospective summary)
- **Run dates:** 2026-10-27 to 2026-10-30
- **Executor:** M2
- **Git commit:** `8618eca` (merged to `main` via PR #2, `f80bbfe`)
- **What changed and why:** NYSE-aligned total-return panel (Adj Close excluded because it embeds post-2023 dividends), 15 point-in-time features, IC/Newey-West/BH metrics, draft `setup.yaml` marked DRAFT.
- **Outcome:** no model results; 24 tests pass; holdout not read.
- **Decision:** M1 integrates the draft with the revised protocol (Entry 3).

#### Entry 3: M1 v3 development run (revised monthly protocol)
- **Written (UTC):** 2026-10-31 (summary of M1's published evidence)
- **Run date (UTC):** 2026-10-30 01:44
- **Executor:** M1
- **Git commit:** local `b924507`, published as `b956b40` on branch `m1/outcomes-20261030`; protocol commit `e75f432`; M2 code base `f80bbfe`
- **run_log rows:** R0001–R0030 in `results/run_log.csv` on that branch (not yet on `main`)
- **What changed and why:** monthly label, cash 0, training-frozen vol21/q80 gate, arithmetic volatility, 11 purged folds; Ridge (17 alphas) and LightGBM (4 Optuna trials per year, 44 total); portfolio variants (plain, kill-switch, lag-1 diagnostic) and benchmarks.
- **Search volume (for DSR):** 187 Ridge inner fits, 44 Optuna trials, 22 final ML fits, plus dependent portfolio/cost variants. These are nominal counts, not independent trials; the effective number of trials is not yet certified.
- **Outcome (validation 2013–2023, plain variants, net of 5 bps):**

  | Model | Mean monthly IC | IC 95% HAC CI | Net Sharpe | Total return |
  |---|---|---|---|---|
  | Rule | 0.112 | [−0.003, 0.227] | 0.680 | +121% |
  | Ridge | 0.025 | [−0.088, 0.139] | 0.624 | +105% |
  | LightGBM | 0.132 | [0.033, 0.231] | 0.730 | +153% |

  Paired ΔIC vs Rule: Ridge −0.087 [−0.235, 0.061]; LightGBM +0.020 [−0.128, 0.168]. Benchmarks over the same period: SPY buy-and-hold Sharpe 0.797, 60/40 0.830, equal weight 0.844.
- **Decision:** selection rule keeps the **Rule** (no ML model has a paired ΔIC lower bound above 0). No sign flip, gate retuning or feature deletion after seeing outer results. Holdout evaluations: 0; `freeze_ready: false`. Note for the report: all three strategies have a lower Sharpe than the passive benchmarks in development.

#### Entry 4: Snapshot protection and verification
- **Written (UTC):** 2026-10-31
- **Run date (UTC):** 2026-10-31
- **Executor:** M2
- **Git commit:** `cc9edd8`, `edd6942` (merged via PR #4, `399f498`)
- **What changed and why:** download script no longer writes into the frozen snapshot folder; `scripts/verify_snapshot.py` added; ledger file renamed (trailing dot broke Windows checkouts). The M2 machine's snapshot, overwritten by a test download on 30/10, was restored from the audited archive (`rar_sha256` 945a2a73…).
- **Outcome:** five CSVs match M1's receipt hashes; panel content unchanged. No model result affected.
- **Decision:** snapshot package prepared for M4/M5 independent reproduction.

#### Entry 5: Distribution reconciliation against independent sources
- **Written (UTC):** 2026-10-31
- **Run date (UTC):** 2026-10-31
- **Executor:** M2
- **Git commit:** branch `m2/issuer-distributions`
- **What changed and why:** closes M1's audit items on distribution amounts and payable dates. Sources: SSGA (SPY), iShares (IEF, TLT), Nasdaq (QQQ, 2012 onwards). Only ex-dates before 2024 kept; raw downloads not stored. While first inspecting the SSGA workbook, three 2026 SPY dividend amounts were printed to the console; no prices or returns were read and nothing was computed from them.
- **Outcome:** 548 vendor events match within ±0.001 USD. Two vendor errors found: QQQ 2020-09-21 (missing 0.38824) and TLT 2012-11-01 (missing 0.269553), each understating one day's total return by ≤ 0.22%. SPY exceptions from M1's audit explained. QQQ 2006–2011 not covered by the free source. Details: `results/data_quality/distributions/README.md`.
- **Decision / next step:** M1 to decide whether to keep the frozen snapshot and disclose (recommended for this round) or patch the two dividends (requires a ledger entry before rerunning). `pay_dates.csv` available for the cash engine.

#### Entry 6: Descriptive five-gate triage (notebook 04) and label/feature documentation (notebook 03)
- **Written (UTC):** 2026-10-31
- **Run date (UTC):** 2026-10-31 08:05
- **Executor:** M2
- **Git commit:** `c5d3f8a` (notebooks committed before the run)
- **run_log rows:** R0031
- **What changed and why:** completes the guideline's five triage gates on the same window as M1's IC/BH triage (first inner training window, 2007-02..2009-09, 32 months): placebo (previous-month feature), IC with Newey-West CI (lag 3), ICIR, decay at 2–3 months, rank-bucket shape, rank stability and top-minus-bottom spread vs 2× round-trip cost, Benjamini–Hochberg. Descriptive only; the fixed 15-feature set is retained as committed. Validation and holdout data not used.
- **Outcome:** reproduces M1's triage exactly (max |ΔIC| ≈ 1e-16). No feature survives BH; only `rvol_ratio_21_63` has a raw IC CI excluding 0. `mom_252_skip21` (the Rule score) has IC ≈ 0.003 in this 2007–2009 window. `mom_126` and `cs_rank_mom_126` give identical ICs (same ranking). The two market-state features have no cross-sectional IC (M1's table shows 0.000; it should read "undefined").
- **Note on provenance:** R0031 shows `git_dirty = True` because an unused, untracked script (`scripts/download_cash_rate.py`, the old IRX downloader, not imported by any notebook) was present. The code that ran is commit `c5d3f8a`. The script was moved out of the repository afterwards; the run was not repeated.
- **Decision:** none needed; inputs for PDF Section 4.

#### Entry 7: Clean-clone reproduction test on Windows (not a trial)
- **Written (UTC):** 2026-10-31
- **Run date (UTC):** 2026-10-31 08:44
- **Executor:** M2's machine (prepared with the AI assistant). Not an independent-person check; M4/M5 reruns are still required.
- **Git commit:** fresh clone of `main` (commit in `results/repro_M2_windows_20261031/clone_commit.txt`)
- **What and why:** simulates the instructor's test (clone, data script, pipeline from the root) before writing the README. Two runs of `scripts/reproduce_m1.py`: one on a fresh Yahoo download (`--init-snapshot`), one on the frozen snapshot. Same code, protocol and data as R0001–R0030; nothing was selected or changed, so no trial is added. The temporary clones' run logs were not merged into `results/run_log.csv`.
- **Outcome:** fresh download and snapshot give identical headline tables. Rule, Ridge, benchmarks and the monthly dataset match M1's Mac run. LightGBM rows differ from the Mac reference (Sharpe up to +0.08 on Windows) despite deterministic settings; the selection outcome (Rule) is unchanged in both runs. Evidence: `results/repro_M2_windows_20261031/`.
- **Correction (2026-11-05):** an earlier version of this entry attributed the difference to the platform. That is not established: the Windows test pinned only LightGBM and Optuna (NumPy 2.4.6, pandas 3.0.3, scikit-learn 1.9.0 differ from `requirements.txt`).
- **Decision:** document in README "Expected differences"; M1 to note the LightGBM environment sensitivity in Section 5.

#### Entry 8: M2 data closure, extended triage and Sections 3–4
- **Written (UTC):** 2026-11-05
- **Run date (UTC):** 2026-11-05 11:47
- **Executor:** M2 (prepared with the AI assistant)
- **Git commit:** `e8c2452` (notebooks committed before the run)
- **run_log rows:** R0032 (same data, window and gates as R0031; descriptive, no selection or deletion)
- **What changed and why:** advisory PROCEED/REVISE/STOP labels, top-3 mechanism checks and a DAG (`results/figures/dag_top3.png`; drawn by M2 because the figure was still missing, M3 to review); regime slice by Sharpe and drawdown in notebook 06; inception dates and the SPY 2008-10-13 print checked on issuer pages and NAV; `results/data_quality/download_manifest.json`; PDF Sections 3 and 4.
- **Outcome:** labels 13 REVISE, 2 STOP, 0 PROCEED. Controlling for beta cuts the IC of `mom_126` from 0.106 to 0.042 and of `rvol_ratio_21_63` from 0.191 to 0.040. SPY's 2008-10-13 issuer NAV return is +11.56% against +14.5% in vendor closes. The labels were written after seeing the gates, so they confirm nothing.
- **Holdout exposure disclosed:** on 2026-10-27 an early M2 notebook cell requested prices through 2025-12-31 and printed only its first rows (January 2007). No file from that request was used. Issuer downloads on 2026-10-31 and 2026-11-05 also contained post-2023 rows, filtered in memory except for the printed dividends in Entry 5. No model, metric or backtest used any of this.
- **Decision:** none; inputs for the PDF.

---

## Part 3 — Audit status (M3)

| Check | Status |
|---|---|
| Each `run_log.csv` row matches a git commit and time | Pending (M3) — rows R0001–R0030 are on branch `m1/outcomes-20261030` |
| Protocol commit precedes the first v3 result | Pending (M3): verify `e75f432` against R0001 timestamps |
| Effective number of trials for DSR | Pending (M3, with M1) |
| Independent reproduction (M4, M5) | Pending |
| Freeze recorded | Not yet |
| Holdout evaluations | 0 |
