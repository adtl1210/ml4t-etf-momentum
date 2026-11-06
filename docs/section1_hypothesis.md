# Section 1 Hypothesis and sources of edge

## Mechanism and scope

The development hypothesis is that relative momentum can rank a fixed menu of SPY, QQQ, IEF, TLT and GLD at monthly decision dates. Gradual investor response and portfolio flows may contribute to persistence; compensation for crash risk is another plausible explanation. These are mechanisms to test, not demonstrated causes in this five-ETF sample. Rapid reversals can undermine momentum, motivating a training-fitted volatility gate.

The Rule ranks positive 12-minus-1 momentum among eligible ETFs, selecting at most two at 50% target each and keeping unused capital in zero-interest cash. Ridge and LightGBM are compared with the Rule using the same monthly prediction and account framework. The fixed ETF menu reflects the selected sample and is not a survivorship-free universe.

The narrative was written after development results were observed. The revised protocol/code was committed before the v3 replay, while earlier development results had already been seen. It would be inaccurate to describe the entire research history as preregistered.

## Evaluation and selection

Weak or negative predictive and net trading results would challenge the hypothesis. A confidence interval that includes zero means the data do not clearly establish a nonzero effect; it does not prove the effect is zero. Cost sensitivity and performance under stressed market windows are reported with their assumptions, including the finite tested cost grid.

The recorded operational selection rule keeps Rule by default. An ML candidate must have a positive lower 95% HAC bound for paired monthly IC improvement over Rule, net Sharpe at least 0.05 above Rule, and positive total net return. If both qualify, lower turnover wins, then Ridge breaks a tie. In development neither ML candidate cleared the paired-IC condition; Rule remains the candidate, not a frozen production model. No model evaluation on 2024–2025 has been recorded; M2 reports an earlier request through 2025 displaying only 2007 rows, and the scope of exposure requires audit. The holdout remains locked for evaluation.

## Primary references

1. Jegadeesh and Titman (1993), “Returns to Buying Winners and Selling Losers,” *Journal of Finance*, 48, 65–91.
2. Moskowitz, Ooi and Pedersen (2012), “Time Series Momentum,” *Journal of Financial Economics*, 104, 228–250.
3. Daniel and Moskowitz (2016), “Momentum Crashes,” *Journal of Financial Economics*, 122, 221–247.
4. Barroso and Santa-Clara (2015), “Momentum Has Its Moments,” *Journal of Financial Economics*, 116, 111–120.
5. Moreira and Muir (2017), “Volatility-Managed Portfolios,” *Journal of Finance*, 72, 1611–1644.

## What could break this

Five selected ETFs provide a small and survivor-selected cross section; selection effects need not have a known direction. Regime changes, data revisions, unverified dividend cash timing and trading frictions may materially alter results. LightGBM's cross-environment rerun has a material discrepancy. A 10 bps cost is a tested scenario, not a verified break-even threshold.

Correction recorded 6 November 2026: the previous version used wording implying prior registration of the full search and asserted a 10bps break-even. The chronological and cost qualifications above replace those claims; prior revisions remain in Git history.
