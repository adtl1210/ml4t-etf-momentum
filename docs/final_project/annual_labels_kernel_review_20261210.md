# Annual monthly-label kernel — 2026-12-10

Status: review prototype. No real 2024–2025 prices, labels, NAV or strategy results were opened or used. This pure function is not a downloader, runner or authorization to open holdout.

The function forms each label from the next session open after a monthly close to the next session open after the subsequent monthly close. Distributions after entry and on or before exit are included. At an annual decision, only labels whose exit strictly precedes that decision are returned; cash return is zero. It checks the full supplied XNYS session sequence and 20-symbol cross section and refuses split events until their share/price basis has been reviewed. It cannot prove the vendor snapshot is point-in-time or complete.

On the selected development snapshot ending 2023-12-29, 4,280 eligible labels matched the existing development labels exactly; latest label end was 2023-12-01. On this Mac, all 56 `final_m1_development` tests passed together, including synthetic boundary, distribution, future-invariance, missing-session and split-rejection tests. This does not establish cross-platform reproducibility or validate holdout inputs.

Outstanding: reviewed corporate actions and source/share units; integration with as-of features and fixed-parameter model; continuous account with settlement, risk and recovery; comparable benchmarks; documented freeze and approval consistent with the actual team process; and a real-data end-to-end runner. Previous data-vintage, survivorship and reproducibility limitations still apply.
