# M1 post-result fold-2014 diagnostic

2026-11-06T03:56:36.140227+00:00 — Before execution: repeat the 2014 development fold with the M4 primary library versions (LightGBM 4.6.0, Optuna 4.8.0, numpy 2.3.5, pandas 2.2.3, sklearn 1.8.0, scipy 1.17.0, pyarrow 26.0.0) in a separate Mac arm64 Python 3.13.13 environment. M4 used Linux x86_64 Python 3.13.5 and secondary dependencies also differ. Fixed input panel and code, 17 Ridge and 4 LightGBM inner fits plus 2 final fits. This is a post-result diagnostic, not a new model-selection exercise or independent M4/M5 certification. No 2024–2025 data or performance will be opened.

2026-11-06T03:59:18.881621+00:00 — Before execution: rerun the 2014 fold from the saved M4 development monthly CSV using the isolated Mac environment with M4 primary versions. Compare with M4 and M1 outputs. CSV serialization changes are possible; this is not a reconstruction of the M4 in-memory panel. Repeat 17 Ridge and 4 LightGBM inner fits plus two final fits. Post-result diagnostic only; no holdout or selection.

2026-11-06T04:01:22.787779+00:00 — Before execution: rerun fold 2014 using the saved M1 monthly CSV with the same isolated Mac/M4-version environment as the M4 saved-CSV diagnostic. Compare serialized datasets; parsing can change floating-point values. 17 Ridge and 4 LightGBM inner fits plus two final fits. No holdout, no model selection.

2026-11-06T04:03:39.314760+00:00 — Before execution: repeat 2014 fold using saved M1 monthly CSV and pandas float_precision=round_trip. Same isolated Mac/M4-version environment as default CSV parser probe. This tests parser/serialization sensitivity; 17 Ridge and 4 LightGBM inner fits plus 2 final fits. No holdout or model selection.

2026-11-06T04:07:34.916692+00:00 — Before execution: rebuild identical pre-2024 raw snapshot in memory twice with pandas 2.2.3 CSV parser high vs round_trip, keeping Mac/M4-version environment, calendar, code and all other inputs fixed. Each 2014 fold repeats 17 Ridge + 4 LightGBM inner fits and 2 final fits; diagnostic after observed results, no holdout or selection, no raw/panel overwrite.

2026-11-06T04:16:25.660933+00:00 — Completion: all six probe processes exited 0. In-memory and raw-parser probes selected trial 1; M1 serialized CSV with high parser selected trial 0 and round_trip selected trial 1; M4 serialized CSV with high parser selected trial 0. See JSON outputs. No holdout read. These are dependent post-result diagnostics, not model selection.
