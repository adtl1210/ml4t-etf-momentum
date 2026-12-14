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

---

## M3 independent rules and timing review — recorded 2026-12-07 14:19 UTC

- **Reviewer:** M3 (rules and decision ledger)
- **Review date:** 2026-12-07 (recorded 2026-12-07 14:19:40 UTC; no earlier entry backdated)
- **Scope:** Static audit of Draft PR #18 code, prototypes, and configuration (`setup.yaml`, `src/etfmom/*`, `experiments/final_20261202/*`, `experiments/final_risk_prototype/*`, `experiments/final_m1_development/*`, and `docs/final_project/*`).

### Rule-by-Rule Verification & Lookahead Audit (t-1 vs. t)

*(Timing convention: Decisions are evaluated using market closes and account values known at the end of day `t`, and trades can execute no earlier than the next market open `t+1`. Thus, day `t` close is `t-1` information relative to `t+1` execution.)*

1. **95% Recovery Rule**
   - **What it does & where it lives:** Checks at month-end whether every ETF chosen in the prior recovery decision has reached at least 95% of its frozen dollar target before allowing the portfolio to step up from 25% → 50% → 100% (`experiments/final_risk_prototype/recovery_ramp.py`, lines 10–34 and 104–128; `experiments/final_m1_development/adaptive_account.py`, lines 116–118 and 133–134). An empty target list never counts as completed.
   - **Lookahead check (`t-1` vs. `t`):** Strictly causal in the prototype — it compares shares already held against day `t` closing prices to set targets for `t+1` open, using no future prices.
   - **Integration status:** **Synthetic prototype only** (`adaptive_account.py` requires `synthetic=True`). It is **not integrated** into the main backtest engine (`src/etfmom/backtest.py` or `experiments/final_20261202/paydate_engine/etfmom/backtest.py`).

2. **Cancellation of Remaining Buy Orders**
   - **What it does & where it lives:** Once all recovery targets reach at least 95% at month-end, any unfilled buy shares left over from the prior recovery target are canceled while sell orders remain intact (`experiments/final_risk_prototype/recovery_ramp.py`, lines 120–127; called in `experiments/final_m1_development/adaptive_account.py`, lines 117–118, alongside general buy blocks at lines 132 and 140). Because the simulator tracks desired share counts rather than live broker tickets, cancellation works by lowering the desired share count to current holdings.
   - **Lookahead check (`t-1` vs. `t`):** Strictly causal — evaluated at month-end close `t` before placing next-open (`t+1`) orders.
   - **Integration status:** **Synthetic prototype only**. The main backtest engine (`src/etfmom/backtest.py`, lines 74–85) does not have 95% buy cancellation; it only overwrites targets monthly or blocks buys during a permanent risk latch.

3. **Waiting / Cooldown Period (3 Calendar Months)**
   - **What it does & where it lives:** When account drawdown reaches the active no-buy threshold (e.g., 15% in Candidate A), new purchases are blocked and a 3-calendar-month timer starts; re-entry can only be evaluated at the first month-end on or after that 3-month date (`experiments/final_risk_prototype/risk_calibration.py`, lines 174–221; called daily in `experiments/final_m1_development/adaptive_account.py`, lines 110–114). Staying in drawdown does not restart the clock every day.
   - **Lookahead check (`t-1` vs. `t`):** Strictly causal — drawdown is measured from day `t` closing portfolio value to decide `t+1` open restrictions.
   - **Integration status:** **Synthetic prototype only**. It conflicts with the current main engine and `setup.yaml` (line 74), which enforce a permanent, non-recoverable risk latch (`src/etfmom/kill_switch.py`, lines 18–38).

4. **Recovery Signal (SPY Trend/Momentum Gate & 25% → 50% → 100% Ramp)**
   - **What it does & where it lives:** After the 3-month wait ends and drawdown falls below the no-buy threshold, buying resumes only if SPY is above its 200-day moving average and has positive 63-day total return (`experiments/final_risk_prototype/risk_calibration.py`, lines 182 and 219). Exposure then steps up monthly (25% → 50% → 100% → normal mode), pauses buying if the signal fails before completion, and restarts at 25% when the signal returns (`experiments/final_risk_prototype/recovery_ramp.py`, lines 51–101; combined multiplicatively with the volatility gate and drawdown halving in `experiments/final_m1_development/adaptive_account.py`, lines 115–123).
   - **Lookahead check (`t-1` vs. `t`):** Causal helper definitions for SPY 63-day momentum, 200-day trend, and training-only 80th-percentile volatility exist (`src/etfmom/features.py`, lines 52 and 57; `src/etfmom/volatility_gate.py`, lines 11–28; `experiments/final_risk_prototype/risk_calibration.py`, lines 141–171). However, `adaptive_account.py` currently relies on pre-supplied synthetic flags rather than computing these indicators from real market data, so causal wiring still must be verified when integrated.
   - **Integration status:** **Synthetic prototype only**; not connected to real data, nested cross-validation folds, or the main backtest engine.

5. **20% Drawdown Stop (Hard Kill-Switch)**
   - **What it does & where it lives:** Whenever portfolio drawdown from its all-time peak reaches or exceeds 20%, all buying is permanently halted and full liquidation is requested for the rest of the account run (subject to settled shares and daily 1% volume capacity). Implemented in both the main backtest engine (`src/etfmom/kill_switch.py`, lines 18–38; `src/etfmom/backtest.py`, lines 65, 85, and 96–98; `experiments/final_20261202/paydate_engine/etfmom/backtest.py`, lines 67, 95, and 106–108) and the adaptive prototype (`experiments/final_risk_prototype/risk_calibration.py`, lines 203–206; `experiments/final_risk_prototype/recovery_ramp.py`, lines 76–77; `experiments/final_m1_development/adaptive_account.py`, lines 109–125).
   - **Lookahead check (`t-1` vs. `t`):** Strictly causal — triggered from the prior session's closing portfolio value (`t-1` close) before any next-open (`t`) trades occur.
   - **Integration status:** **Integrated in the main backtest engine** (permanent latch version) and **present in the synthetic adaptive prototype**, though settlement delays and volume caps mean realized losses can exceed 20%.

---

### Open Ambiguities & Edge Cases (Questions for Instructor)

1. **Outdated `setup.yaml` vs. Final-Project Prototype:** `setup.yaml` still specifies the midterm rules: 5 ETFs, top 2 at 50% each, permanent kill-switch with no recovery, and MAE-tuned models with 17 Ridge alphas and Optuna LightGBM (`setup.yaml`, lines 6–87 and 122–183). Meanwhile, PR #18 explores 20 ETFs, top 5 at 20% each, `TSMOM_full252`, RMSE-tuned simplified grids (`experiments/final_m1_development/fit_development_models.py`, lines 27–71), and Sharpe-selected A/B/C adaptive risk (`experiments/final_m1_development/calibrate_synthetic.py`, lines 12–44). Which specification is official for final grading, and should `setup.yaml` be formally updated?
2. **Unintegrated Risk & Validation Pipeline:** The adaptive recovery logic only runs in `adaptive_account.py` (`synthetic=True`) and resets every 24 months in `calibrate_synthetic.py`, instead of preserving continuous account state across the 11 annual walk-forward folds. Can we treat the adaptive rules as proposed design only if full real-data integration is not completed before freeze?
3. **Refreshing Targets When Recovery Is Incomplete:** When a prior recovery step fails to reach 95%, `adaptive_account.py` (lines 126–134) still overwrites the old frozen dollar targets with the new month's top-5 ETF picks and current portfolio value, conflicting with the 2 December decision to keep prior targets frozen (`docs/final_project/m1_recovery_decisions_20261202.md`, line 10). How should ETF rotation interact with an unfinished recovery ramp?
4. **Empty Eligible List During Active Recovery:** If month `k` had valid ETFs that hit 95% by month `k+1`, but month `k+1` has zero eligible ETFs (`decisions[day] = {}`), the prototype still advances the recovery multiplier at month `k+1` and then stalls indefinitely at month `k+2` because the new target list is empty (`adaptive_account.py`, lines 117–134). Should an empty monthly selection pause advancement immediately?
5. **Price Moves Distorting the 95% Completion Check:** Checking `held shares × closing price >= 95% of frozen dollar target` (`recovery_ramp.py`, lines 10–34) means a 100%-filled order can fail the 95% test if prices dip >5%, while an 80%-filled order can pass if prices rally >19% (canceling the remaining buy). Also, when high-volatility + drawdown halving + 25% recovery combine (`mult = 0.0625`, or 1.25% per ETF), whole-share rounding and fee-adjusted position caps can leave >5% shortfalls. Should completion check filled share counts or closing market value?
6. **3-Month Calendar Date vs. 3 Monthly Rebalances:** Adding 3 calendar months (`risk_calibration.py`, lines 214–218) can miss a month-end trading session by 1–2 days around February or weekends (e.g., triggering on Nov 29 sets `wait_end` to Feb 29, which misses the Feb 28 trading close and forces a ~4-month wait). Should cooldown count **3 month-end rebalances** instead of exact calendar dates?
7. **High-Volatility Regime Relaxing No-Buy Thresholds (Candidates B & C):** In Candidates B and C, entering high volatility raises the no-buy threshold (e.g., 12% → 18% in B; `risk_calibration.py`, lines 10–14). This allows an account stuck in `no_buy` at 14% drawdown to **exit** `no_buy` precisely when volatility spikes, and re-enter `no_buy` when volatility calms down (`test_adaptive_account.py`, lines 81–93). Is this intended?
8. **Zero-Interest Cash Trap Without Peak Reset:** Because cash earns 0% (`cash_rate = 0`) and the high-water mark never resets (`adaptive_account.py`, line 109), an account that sits mostly in cash while drawdown exceeds the no-buy threshold (e.g., ≥15% in Candidate A) can never recover below the threshold to resume buying (`docs/final_project/adaptive_risk_draft_en.md`, line 27). Should a peak reset or partial-cash rule apply, or is permanent cash after deep drawdown acceptable?
9. **Daily vs. Monthly Gate Checks & Mid-Month Signal Loss:** `adaptive_account.py` checks the volatility regime daily (lines 110, 123, 138) instead of only at month-end, whereas `recovery_ramp.py` (lines 86–87) ignores mid-month loss of the SPY recovery signal, letting capacity-delayed buys continue until month-end. Which cadence should govern each control?
10. **Settlement Lag, Restricted Dividends, & Exact Boundary Rounding:** `adaptive_account.py` (line 72) omits the May 2024 T+1 settlement transition present in `src/etfmom/backtest.py` (line 15, which itself lags one extra session relative to open-to-open settlement). In addition, unreleased dividend receivables remain locked inside NAV, artificially dampening measured drawdown over multi-year runs, and `drawdown >= 0.20` (`risk_calibration.py`, line 205) lacks the floating-point boundary protection used in `StrictKillSwitch` (`nav <= peak * 0.80`).

---

### Holdout Boundary & Member Confirmation Log

- **Holdout status confirmation:** M3 verifies that **no 2024–2025 holdout data was opened, read, or evaluated** during this rules and configuration audit (`holdout_evaluations: 0`). All code checks used static source inspection and synthetic-only specifications, and no new model or backtest run was executed.
- **Required team sign-off before any freeze or holdout run:** Because Git history alone cannot verify what each teammate viewed locally, all five members must individually confirm below whether they have accessed or evaluated any 2024–2025 prices, returns, or strategy outcomes.

| Member | Role | Viewed 2024–2025 raw prices/returns? (Yes/No) | Ran or viewed 2024–2025 strategy results? (Yes/No) | Notes / Exceptions Disclosed | Date & Initials |
|---|---|---|---|---|---|
| M1 | Model & Backtest (Coordinator) | Pending | Pending | | |
| M2 | Data & Features | No | No (0 holdout evaluations) | Prior Oct/Nov download & ratio disclosures recorded in Entries 5 & 8 above; further exceptions in the M2 entry of 2026-12-08 below | 2026-12-08 / M2 |
| M3 | Rules & Decision Ledger | No | No (0 holdout evaluations) | Static code/config audit only | 2026-12-07 / M3 |
| M4 | Evaluation & Independent Rerun | Pending | Pending | | |
| M5 | Written Report & Presentation | Pending | Pending | | |


---

## M2 holdout confirmation, temporary file and final data tasks — recorded 2026-12-08 15:09 UTC

- **Author:** M2 (data and features), prepared with an AI assistant on M2's Windows machine. Nothing below is backdated.

### Individual holdout confirmation (M2)

M2 states: **No**, M2 has not viewed 2024–2025 prices or returns, and **No**, M2 has not run or viewed any 2024–2025 strategy result (backtest, Sharpe, IC or other metric). M2's row in the confirmation table above was filled in on this date. Known exceptions, none of which fed a model, metric, backtest or selection:

1. Entry 8: the 27 October notebook requested prices through 2025-12-31 and displayed only January 2007 rows.
2. `Adj Close / Close` ratios on 2023-12-29 published in the midterm material summarise distributions paid after 2023 (Exposures section of the 6 November entry).
3. The 4 December distribution reconciliation parsed issuer and Nasdaq files in memory; those files also list post-2023 distributions, which were filtered out by ex-date before 2024 and not printed. Three December 2023 distributions pay in January 2024 (payable dates of development dividends, not holdout prices).
4. For XLB, XLE, XLK, XLU and XLY, issuer per-share distributions are about twice Yahoo's, which implies a post-2023 2-for-1 split that Yahoo applied backwards to 2006–2023 levels (PR #19). The development snapshot therefore carries this one piece of post-2023 corporate-action information.

### `data/raw/etf_prices.csv` (open item from the 6 November entry)

M2 does not know what this file contained. It was seen in a directory listing on 2026-10-28, removed minutes later, never opened, never committed, and not referenced by any code. Its contents cannot be reconstructed; it is recorded as **unknown**. No model, metric, backtest or selection used it.

### Final-project data tasks performed today (development only)

- `experiments/final_20261202/content_fingerprint.py` (+5 synthetic tests): value-level hashes of a table, independent of file bytes. M2's candidate panel, monthly features and corrected QQQ file are fingerprinted in `docs/final_project/evidence/m2_20261208/content_fingerprint_m2.json`. M1 runs the same tool on the files used by the 8 December runs (panel `18a7f9…`) so the team can confirm one snapshot without exchanging data.
- `experiments/final_20261202/download_holdout_20.py` (+7 synthetic tests): one-shot holdout downloader for the 20-ETF universe. It refuses to touch the network unless a freeze record approved by M1 and M3 exists, the checkout is the tagged freeze commit with no changes, the development files match the frozen hashes and an exact confirmation sentence is given; it reserves its single use on disk before any request. **It was not run against the vendor; no 2024–2025 data were requested or read.** `scripts/download_holdout.py` (midterm lock) is unchanged.
- `experiments/final_20261202/m2_feature_triage.py` (+2 synthetic tests): descriptive single-feature IC triage on decisions whose label ends before 2013-01-31 (first outer decision), Newey–West 95% intervals. Run once on the candidate snapshot (`docs/final_project/evidence/m2_20261208/feature_triage_pre2013.json`): no feature's interval excludes zero; the Rule's 12-1 momentum has mean IC −0.012; three market-state features are not rankable. **Recorded as a description, not a selection step: no feature was dropped or chosen from it.** It was run after the 2013–2023 development results had been observed.
- `docs/final_project/m2_final_data_status_20261208.md`: snapshot reconciliation, open data issues with bias direction, and the holdout download procedure. README and a draft of report Sections 3 and 4 (`docs/report/section3_4_draft.md`) were updated accordingly.

Limits: same machine and operator as the earlier M2 work, not an independent review; the snapshot is not yet accepted by M1 or frozen; no holdout evaluation exists (`holdout_evaluations: 0`).

---

## Sole-operator process and evaluation-runner review — recorded 2026-12-10 06:14 UTC or later

The user requested completion without relying on the other inexperienced team members and authorized work toward the 2024–2025 evaluation. The proposed change from team M1+M3 approval to an explicitly disclosed user-authorized sole-operator mode is documented in `docs/final_project/evaluation_runner_review_20261210.md`. This does not assert that M3 signed off, that M4/M5 reran the work independently, or that all participant exposure has been established. The user's own statement is that they did not view 2024–2025 strategy NAV/performance. Earlier raw-data exposure and uncertainty remain in prior entries.

Review-stage data, model, account, benchmark and one-shot components have been tested using fabricated evaluation-period observations. The selected 2006–2023 snapshot and invented later observations were also used to check the December 2023 signal. No real 2024–2025 data or strategy outcomes were accessed during this entry. This is not a freeze or an authorization record. See the linked review for split-basis limitations and remaining gates.

---

## Post-data-access split-basis amendment — recorded 2026-12-10 06:30 UTC or later

The user requested the 2024–2025 run. Under the recorded sole-operator freeze, the one-shot vendor download returned all 20 symbols. Before any strategy or benchmark evaluation, inspection of the download receipt identified IJH 5:1 on 2024-02-22 and XLB, XLE, XLK, XLU, XLY 2:1 on 2025-12-05. The original protocol's split guard stops on these rows. Issuer sources confirm the events, and selected historical prices were inspected for basis checking. State Street's 2025-11-18 closing prices matched twice the Yahoo close to the cent for all five sector ETFs; IJH's Yahoo close times five was within approximately 0.04% of BlackRock's 2023-12-20 fund NAV, which is a different measure. One XLK dividend sample and post-warmup dollar-volume minima were also checked, without strategy or benchmark performance.

The proposed amendment `docs/final_project/split_basis_amendment_20261210.json` uses Yahoo's assumed retrospective split-adjusted equivalent-share basis and preserves event metadata while avoiding a second position adjustment. Volume and historical per-share distributions are not independently certified; equivalent-share integer rounding is not necessarily actual pre-split share rounding. The data source and model, parameters, risk, benchmark, cost and execution assumptions were not changed in response to performance. This is an amendment after evaluation data access, not the pristine original frozen holdout. Its results, if successfully produced, must be labelled exploratory adaptive walk-forward and disclose these limitations. An unexpected split is rejected.

---

## Exploratory adaptive evaluation observed — recorded 2026-12-10 06:38 UTC or later

Following the original one-shot download and the separately documented, post-data-access split-basis amendment in PR #30, the amended pipeline evaluated the fixed LightGBM/risk-C strategy and two benchmarks once. These 2024–2025 strategy outcomes have now been observed and cannot be treated as sealed or used as an untouched future holdout. Do not change the model, risk selection, benchmark or data rules in response and then portray the same period as independent.

With 5 bps per filled side, restricted dividend receivables and USD 100,000 initial capital, final NAV was approximately $129,757 for LightGBM, $147,013 for SPY buy-and-hold and $132,768 for equal-weight 20. Corresponding maximum drawdowns were 11.18%, 18.40% and 17.93% respectively. The strategy no-buy, hard stop and recovery phases did not trigger during this interval. The full numbers, model cutoff details, assumptions and limitations are recorded in the evaluation receipt and English summary. Same-machine post-run audits checked file hashes, NAV identities, modeled fees, calendar endpoints, nonnegative cash and observed capacity usage; they do not establish vendor PIT, dividend completeness, genuine share-volume units or independent reproducibility.

The output is an exploratory adaptive walk-forward result after data review, not a pristine holdout or a fixed model test. Its use of 2024 outcomes as training data for 2025 was pre-specified, and the final strategy and risk parameters were selected after development results had already been observed. A single operator with AI performed the checks; there was no independent M3 signoff and prior participant exposure remains uncertain.


## 2026 candidate exposure self-report and runner prototype — recorded 2026-12-14

The user stated they personally have not viewed prices, returns or separate strategy performance for January–November 2026. This is the user's self-report, not an attestation for all people or tools. The earlier ledger entry reporting three 2026 SPY dividend amounts printed during source review remains applicable. The 2026 candidate is not represented as entirely unexposed, and instructor acceptance is unresolved.

Preparation reused already observed data through 2025, fitted the previously chosen LightGBM specification once and did not access 2026 market data. The development source is not PIT-certified; earlier decisions and trials remain part of the research history. A runner prototype with local single-use reservation, frozen input checks and four accounts passed synthetic tests only; no 2026 one-shot performance has been computed. This is not an independent review or final freeze. See `docs/final_project/rebuild_candidate_20261214.md` and `docs/final_project/exposure_self_report_20261214.md`.


## Candidate period selected — recorded 2026-12-14

The user selected 2026-01-02 through 2026-11-30 as the proposed next evaluation period. The user had reported not viewing 2026 prices, returns or strategy performance during January–November; prior exposure of three SPY dividend values remains recorded. The user asked not to disclose the exposure; the record preserves it and does not assert the sample is pristine. The candidate still lacks an approved freeze, verified PIT source or 2026 performance. The draft prototype now prespecifies Newey–West IC and 21-session block-bootstrap Sharpe intervals on its one set of account outputs; these diagnostics were tested only on synthetic data.


## User-requested 2026 download preparation — 2026-12-14

The user requested that 2026 ETF prices be downloaded. Before any candidate 2026 price access, a separate data-only downloader, its local reservation, the selected model hash and a source/protocol lock were prepared. The fixed period remains 2026-01-02 to 2026-11-30. The execution runner is separately reserved and must reuse the downloaded files, not fetch again. This is a prospective lock of an historical test process, not instructor approval, proof of unexposed 2026 data or PIT certification. Earlier 2026 dividend exposure and the user's self-report remain in the ledger.

## Candidate 2026 data download — recorded 2026-12-14

Following the user's request, the data-only process locked code/model/protocol at commit `9bde2f79e84a9b418c2e5e06dce74b661e7234a7` before vendor access and downloaded 20 Yahoo ETF files for 2026-01-02 to 2026-11-30. Twenty files each have 229 XNYS sessions, and their recorded hashes match. The receipt flags one IWF split and one VUG split; the status is `DOWNLOADED_SPLITS_REQUIRE_REVIEW_DO_NOT_RUN`. No model, strategy, benchmark, NAV or performance was computed on this download. This record does not erase the earlier reported 2026 dividend exposure or establish a PIT-certified or pristine holdout. The receipt and lock record are under `results/holdout_2026_data_access_20261214/`; raw vendor data stay local.
