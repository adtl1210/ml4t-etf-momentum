# Information availability audit — 28 October 2026

| Field | Earliest allowed strategy use | Evidence/status |
|---|---|---|
| Daily OHLC/volume | After that session close for monthly decision; next-open order | Chronological convention verified in design; actual historical release/revision vintage unavailable |
| Next-session open | Fill observation only after execution; never a feature at prior close | Revised engine integration pending |
| Dividend amount/ex-date | Historical economic return and entitlement accounting at event; announcement-time evidence needed if used to anticipate a dividend | SPY72-event reconciliation partial; one amount and one payable chronology exception; other funds pending |
| Pay-date | Convert receivable to spendable cash only under verified payment/release convention | Absent from panel; not certified |
| Split/price units | Compatible historical price, share, volume and dividend basis required | Raw split events screened; historical provider restatement vintage unresolved |
| IRX cash rate | Only after historical publication time; lag if that cannot be established | Date alone does not prove release-time availability. Current revised setup uses zero cash interest; do not silently use IRX |
| Features | After all required historical daily inputs available | Three prefix tests pass for archive features;15 momentum reconstruction cases pass |
| Vol gate | Training monthly SPY quantile frozen for outer year | Revised helper tested; archive expanding-percentile gate differs; archive uses log-return volatility while revised contract specifies arithmetic total returns |
| Labels | Usable for fitting only after full exit endpoint has occurred | Archive21-session label is incompatible with accepted monthly label; must rebuild |
| Scaling/tuning/calibration | Fit on specified purged historical partitions only | Revised folds audited; full revised model pipeline not yet executed |
| Universe | Selected fixed menu | Current surviving ETF selection, not a survivorship-free historical universe |

No complete historical data vintages are available in this audit. Internal consistency, data snapshot hashes and time-causal transformations do not establish full point-in-time source accuracy. No holdout data were read.
