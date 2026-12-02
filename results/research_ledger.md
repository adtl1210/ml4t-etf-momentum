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

---

## M3 audit and subsequent development work — recorded 2026-11-06

This section is appended on 6 November; execution times below are the original recorded times when available. No earlier entry is backdated. Existing R0001–R0031 entries are present on main at base commit `1b9c1acd`; the earlier note that R0001–R0030 were not on main was true at the time of that entry and is now superseded.

### Timeline and trial inventory

The local original protocol/code commit `e75f432d5a310a0ec553bee665812c97eb5db16e` has committer time 2026-10-30 01:44:26 UTC; R0001 starts at 01:44:31 UTC. The executed setup hash is `7a1fb0d8733f3a8218190d89d87774868eb532fc22e01ba1bcb8dc019e58ea15`. Local Git history supports that this commit preceded the v3 replay. GitHub publication snapshot `b956b407` was created later and does not independently certify preregistration. Earlier October development results were already observed; the hypothesis/selection is not preregistered before the whole research history. No complete audit of every historical row or unknown trial is claimed.

V3 records 187 Ridge inner fits (17 candidates × 11 folds), 44 LightGBM Optuna trials (4 × 11 folds), and 22 final ML fits. These are model-fit counts, not 253 independent hypotheses. Portfolio/risk/cost variants and later diagnostics are dependent additional runs. Effective independent trials remain unknown; DSR values are sensitivity analyses, not a certified multiple-testing correction.

### M4 run02 and subsequent M1 diagnostics

M4's supplied run02 receipt records execution 2026-11-04 02:04 UTC by an assistant in a Linux container from an archive with synthetic commit `0ca0e0e`, not a human-attested clean clone. M4 reports five input hashes match; setup hash reflects a later metadata revision. Strict output comparison: 12/63 exact; LightGBM differs materially. Holdout not reported accessed. See `docs/audits/M4_run02_diagnosis_20261105.md`.

At 2026-11-05 07:57:55 UTC, the operator recorded the intent to run eight post-result, dependent account replays for volatility-gate and allocation sensitivity with fixed M1 development predictions. These are additional portfolio analyses, not preregistered model selection. Results and the contemporaneous log are in the M4 development package. At 2026-11-05 08:38:02 UTC, the operator recorded a two-run fold-2014 diagnostic on one Mac comparing LightGBM 4.6 and 4.7, each repeating 17 Ridge inner fits, four LightGBM inner fits and two final fits. The 2014 trial values and first prediction matched across those two runs. This does not isolate Linux, Python or other dependency differences and is not independent reproduction. The scripts were run from a local workspace and do not have a verified pre-run source commit; the actual event time and limitations are preserved instead of inventing one.

The historical run02 comparison using the later diagnostic found 12/63 byte matches and 43/63 value matches, with 20 value failures. This retrospective diagnostic does not change run02's NOT PASS status and does not adopt thresholds as an official gate. Comparisons of a reference with itself or the same-agent Mac rerun are not independent checks.

### Clarifications and remaining gates

- The previously described `SPY_BH_plain` is a 100% SPY monthly target implemented in the cash engine; it should not be described as an exact buy-and-hold ledger.
- M2's reported 548 distribution matches and two missing vendor events require source review; the frozen snapshot has not been silently patched. QQQ 2006–2011 coverage, payable-date integration, raw/split vintage and deployable dividend cash remain unresolved.
- Rule is the candidate under the recorded development selection conditions; it is not a freeze. The account NAV includes restricted, unreleased gross distribution receivables.
- M4/M5 independent clean-clones, formal numerical policy approval, M3 review with the team and data/risk checklist remain pending. No record here certifies a holdout evaluation. Current documented holdout evaluations: zero.
- Risk and monitoring documents were corrected on 6 November to follow the implemented 15% no-buy / 20% liquidation ladder, zero-interest cash and no automatic reset. Those document corrections do not change strategy code or results.

### M2 Windows reproduction artifacts added on 6 November

Main now includes `results/repro_M2_windows_20261031/`: the accompanying README reports Windows development reruns with a fresh Yahoo download and the team's snapshot. LightGBM/Optuna were pinned but other package versions differed from M1; strict CSV comparison did not pass and LightGBM results differed. The recorded M2 run does not establish a separate independent M4/M5 pass. The exact operator, logs, source revision and raw-input evidence should be checked before any signoff; the artifacts were added to the repository after their recorded execution. No holdout evaluation is implied.

---

## Restored entries and holdout-exposure disclosure — recorded 2026-11-06 02:21 UTC

Written by M2 (prepared with the AI assistant) after a repository-wide holdout check. Nothing above this heading was changed.

### Why this section exists

Commit `169a28c` (2026-11-06, integration branch based on `1b9c1ac`) removed Entries 7 and 8 from this file, although they had reached this file in `74f2772` (2026-11-05). Entry 8 held the holdout-exposure disclosure that `docs/section3_data.md` points to. The removal looks like an integration side effect. The two entries are restored below word for word from `74f2772`; their original "Written" dates are theirs, and only their position in this file is new. They belong chronologically before the "M3 audit" section.

### Restored from commit `74f2772`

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

### Holdout check of the repository

- **Scope:** every blob reachable from every branch on GitHub, at `origin/main` = `b61e160`, including the contents of docx/xlsx files and the joined `deliverables/M4_20261105/M4_package`. PNG files were not parsed; `fig_cumulative_and_drawdown.png` was opened and ends before 2024. The check printed locations and counts, with numeric values masked.
- **Result:** no 2024–2025 prices, returns, labels, predictions or NAV in the repository. No raw or processed data file was ever committed. The only 2024 dates in data files are two payable dates of 2023 ex-date distributions (SPY 2024-01-31, QQQ 2024-01-15) in `results/data_quality/distributions/`, which the model pipeline does not read. All `run_log.csv` rows (R0001–R0032) have `holdout = False`. `scripts/download_holdout.py` still refuses access and no freeze tag exists.
- **Holdout evaluations:** 0.

### Exposures not previously disclosed

1. **Adj Close ratio published.** `Adj Close / Close` on 2023-12-29 appears in `results/data_quality/windows_rerun.json`, the `check_*` files in `results/data_quality/reruns/`, `notebooks/02_data.ipynb` and `docs/section3_data.md` (TLT 0.889). It was computed to show why Adj Close is excluded. Because Yahoo back-adjusts with later dividends, these ratios summarise distributions paid after 2023 up to the download date, including the holdout years. They do not reveal 2024–2025 prices or returns, and no model, metric or backtest used them. The same information sits in the `Adj Close` column of the frozen CSVs shared with M4/M5; `scripts/build_dataset.py` drops that column before the panel is built.
2. **`data/raw/etf_prices.csv` (contents unknown).** A directory listing on M2's machine on 2026-10-28 showed this file; it was gone minutes later. It was never committed, is not in the audited archive (`rar_sha256` 945a2a73…), and its contents were not inspected. It may or may not be the output of the 2026-10-27 notebook cell in Entry 8. No code in the repository refers to it. M2 to add a dated line here stating what the file was, if known.

### Limits of this check

Git history cannot show what team members viewed or held on their own machines. Before the freeze, each member should confirm in writing that no 2024–2025 data was used for any modelling or selection decision. Separately, the five-ETF menu was chosen in 2026 with the holdout years already known (point-in-time universe = FAIL, disclosed); holdout results inherit that hindsight.


### Coordinator clarification and M3 follow-up — recorded 2026-11-06 02:40:40 UTC

The project coordinator reports that, to their knowledge, no team member viewed 2024–2025 strategy results or performance before the Rule selection. This is the coordinator's present understanding, not individual attestations or independent verification of the notebook/cache. M2's restored Entry 8 says the 27 October notebook requested prices through 2025-12-31, printed only January 2007 rows, and did not feed that request to a model, metric or backtest. M2's 6 November audit separately reports a repository-wide masked scan, later-dividend-adjusted 2023 ratios exposed in notebooks and the frozen CSVs, and a temporary `data/raw/etf_prices.csv` with unknown contents. M3 verified that restored Entries 7 and 8 match the pre-integration text verbatim; M3 has not independently rerun the full masked scan or inspected the missing file.

The coordinator and team still need M2's notebook/cell provenance and individual confirmations. A price request, an indirect adjusted-price ratio, viewing actual holdout prices, and using holdout performance in selection are different kinds of exposure and should not be conflated. No model holdout evaluation is recorded. Freeze and any evaluation remain blocked pending the exposure and existing reproducibility/data audits.


### M3 scope verification — recorded 2026-11-06 03:19:55 UTC

M3 checked the locally available v3 artifacts without printing holdout prices: development panel 2006-01-03 to 2023-12-29, 22,645 rows; last prediction decision 2023-10-31, final label endpoint 2023-12-01; panel and five CSV hashes match the v3 receipt. The runner rejects a panel dated 2024 or later and the builder omits Adj Close. These checks support the provenance of the examined v3 run, not every past notebook, machine or human decision. Detailed distinctions among the M2-reported request, issuer workbook exposure, indirect adjusted-price information and unknown temporary file are recorded in `docs/audits/HOLDOUT_EXPOSURE_20261106_VI.md`. The M2 masked repository-wide scan has not been independently repeated by M3. No holdout strategy performance was calculated during this audit.


### Holdout readiness, coordinator decision and numerical diagnostics — recorded 2026-11-06 04:18:58 UTC

The coordinator chose to keep the frozen development snapshot for the current round and disclose the M2-reported missing QQQ 2020-09-21 and TLT 2012-11-01 distributions. No input or historical result was changed. This is the coordinator's decision; M2/M3 source review, data-vintage/pay-date limitations and team acceptance are still required. The coordinator reports that, according to the information available, nobody used 2024–2025 data; this does not substitute for individual attestations or the outstanding early notebook/cell and temporary-file investigation. The prior exposure details above remain applicable.

Six dependent fold-2014 diagnostics were recorded before execution between 03:56 and 04:07 UTC on 6 November, each repeating 17 Ridge and four LightGBM inner fits plus two final fits, after development results were observed. See `docs/audits/numeric_probe_log_20261106.md` and `docs/audits/numeric_probe_2014_20261106.json`; none was used to select a model. On the same Mac and with the same saved M1 development monthly CSV, pandas high versus round_trip float parsing changed trial 1's early-stopping iteration from 20 to 23 and selected trial from 0 to 1. Differences in the 2014 inner-training data were at most about 2.22e-16 across features and 9.72e-17 in target. This demonstrates numerical sensitivity, not the unique cause of the original M4 run, which used an in-memory panel. Re-reading raw development files with either parser in the same Mac environment retained trial 1. No holdout data were read for these diagnostics.

Five synthetic-only contract tests were added and passed; the local suite passed 35 tests. These tests do not implement an actual holdout runner or certify an independent reproduction. M4 run02 remains NOT PASS; the numerical-value comparison remains diagnostic and has not been ratified. No freeze or holdout evaluation is recorded. See `docs/audits/HOLDOUT_READINESS_20261106_EN.md` and its Vietnamese companion for outstanding gates.


### Coordinator boundary choices and default-engine replay — recorded 2026-11-06 06:28:05 UTC

The coordinator selected a new USD 100,000 paper account for the proposed evaluation, with initial positions, sales receivables and dividend receivables zero, risk stage 0 and high-water mark USD 100,000. The coordinator selected the 2023-12-29 close decision, first execution at the next XNYS open on 2024-01-02, and valuation at the 2025-12-31 close with no mandatory sale at the final open. Existing risk-triggered orders remain applicable; no 2026 price is to be fetched to complete an unfinished label. XNYS dates were verified using calendar metadata, not holdout price data. These are prospective design choices; team freeze, exposure review, data and independent reproduction gates remain outstanding.

The coordinator does not know whether M4 retained the Linux panel and environment and suggested assuming they are unavailable; M4 has not personally confirmed this. An optional boundary extension to the cash engine was made: prior close can be seeded only with a matching explicitly expected prior-session date, and final-open liquidation can be disabled. Existing development defaults remain unchanged. Synthetic fake-data tests passed as part of 43 total local tests. Local one-shot reservation tests are a rehearsal, not a real, tamper-resistant holdout control. The actual holdout downloader remains locked and no real evaluation runner is supplied.

The default-engine regression plan was committed locally as `08b430a390e8280b450a096a67174c3817132553` before the development run. At 2026-11-06 06:23:19 UTC the same-agent Mac run in a fresh local clone recorded process exit 0, comparison exit 0, and 63/63 byte-exact development CSV matches with unchanged default options. The snapshot hashes, panel and executed setup matched the original receipt. This is not an independent M4/M5 run, not a freeze, and not proof that Linux LightGBM is resolved. The replay includes 187 Ridge inner fits, 44 Optuna trials, 22 final fits and dependent portfolio/cost analyses, all as post-result technical regression. Actual evidence and environment are in `results/repro_boundary_default_20261106/`; 2024–2025 holdout data were not read or evaluated.

## Entry — 2026-12-02 05:04:49 UTC: Final-project development and handoff

This entry is recorded now, not retroactively. The following work occurred on 1–2 December after the midterm development results had already been observed. The coordinator requested a 20-US-equity ETF proposal, top-five 20%-per-name targets, Yahoo development data through 2023, and an exploratory baseline; the final adaptive risk and model protocol have not been frozen. Candidate substitutions RSP→IWB, IJR→IWN, IJK→VUG and XLF→VTV were approved by the coordinator for the trial, not certified as a survivorship-free universe. Yahoo returned 20/20 series with 4,529 XNYS sessions each; the source's price/volume vintage and corporate-action completeness remain unverified. The user approved an additive QQQ 2020-09-21 USD 0.38824 distribution correction based on the existing Nasdaq source, preserving the midterm snapshot. A separate corrected development snapshot was created; do not call it unmodified Yahoo.

The coordinator chose, after observing previous development results, an all-dividend-receivables-restricted primary accounting comparison and partial validated-pay-date release as sensitivity. Archived reconciliation supports 115 out of 1,444 observed candidate events under current strict checks, leaving 1,329 without an accepted pay date; this is not a point-in-time announcement-vintage certification. The coordinator confirmed 20-ETF equal weighting with monthly rebalancing on 2 December after the preliminary result was observed.

On 1 December the same operator ran exploratory Rule-only 20-ETF development accounts (fixed latched historical risk, no drawdown overlay as a diagnostic, SPY buy-and-hold, equal-weight 20) on 2013-02-01–2023-12-29, after plans were recorded and after historical results were already known. The model does not implement Ridge, LightGBM, adaptive A/B/C risk, or the proposed recovery logic. See docs/final_project/development_results_20261201.md and evidence receipts for assumptions, performance and limitations. Eight synthetic data/account tests and same-operator structural checks passed; they are not independent or PIT certification.

On 2 December the same operator relocated the prototype scripts to project-relative paths and replayed the already-seen development snapshot on the same Mac: 13/13 account/decision CSVs matched byte-for-byte with the earlier corrected, restricted-dividend diagnostic. This is not an independent M4/M5 run or Windows verification. Synthetic helper tests include 10 data/account/comparator, 14 adaptive risk/recovery and 3 in-memory fingerprint tests on the Mac; prototypes do not form a completed trading system. User decisions remain pending on recovery after partial fills and after reaching 100%.

TEJ NEXT login succeeded but the U.S. tab returned no visible dataset in this session; cause not established. LSEG connector required reauthentication and the coordinator reported no usable LSEG account. The Windows/Mac LightGBM divergence remains unresolved. No team freeze, independent rerun, or new 2024–2025 holdout evaluation has been performed. The individual exposure attestations and earlier data-exposure scope remain unresolved. Do not treat 2024–2025 as certified pristine or open it before the required gates.
