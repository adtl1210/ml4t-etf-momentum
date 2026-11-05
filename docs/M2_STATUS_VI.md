# M2 (người làm pipeline) — tình trạng ngày 30/10/2026

Phân công đang dùng: `docs/ML4T_Phan_cong_v3.xlsx` (mô hình 1 người làm pipeline, người khác kiểm tra).
Chưa có kết quả mô hình hay triage nào. Holdout 2024–2025 chưa được tải hay đọc.

## Đã xong

| Việc | File | Kết quả chính |
|---|---|---|
| Tải dữ liệu 2006–2023 | `notebooks/00_load_development_data.ipynb` | Có chặn holdout: dừng ngay nếu có ngày ≥ 2024-01-01 |
| M2-01 Tải lại trên Windows | `scripts/check_rerun.py` → `results/data_quality/windows_rerun.json` | Số dòng, ngày, cổ tức khớp 5/5 mã |
| M2-02 Panel | `scripts/build_dataset.py` → `data/processed/panel.parquet` (không đưa lên git) | 22,645 dòng = 4,529 phiên NYSE × 5 mã; tổng lợi nhuận có cộng cổ tức tại ex-date |
| M2-03 Notebook dữ liệu | `notebooks/02_data.ipynb`, `results/figures/` | 4 mục khoá, PIT checklist, chất lượng, coverage, survivorship, QQQ/QQQQ |
| M2-04 15 feature | `src/etfmom/features.py` | Chỉ dùng dữ liệu ≤ t; truncation test PASS |
| M2-05 Metrics | `src/etfmom/metrics.py` | IC, CI Newey-West, ICIR, IC theo fold, ΔIC, Benjamini–Hochberg |
| Bản nháp label, CV, phí, backtest, ledger | `src/etfmom/labels.py`, `cv.py`, `costs.py`, `backtest.py`, `ledger.py` | Sẽ sửa theo setup của M1 (xem bên dưới) |
| Test | `tests/` | 24 test pass: `python -m pytest -q tests` |

## Phát hiện cần biết (dùng cho PDF và Q&A)

1. **`Adj Close` chứa thông tin holdout.** Ngày 29/12/2023, `Adj Close / Close` của TLT = 0.889 vì Yahoo điều chỉnh theo cổ tức trả SAU 2023. Project không dùng `Adj Close`; tự cộng cổ tức tại ex-date.
2. **Cổ tức rất quan trọng.** TLT 2006–2023: +86% khi tính cổ tức, chỉ +7.7% nếu chỉ tính giá. Tổng lợi nhuận tự tính khớp Yahoo trong ±0.01%.
3. **Ngưỡng thanh khoản quyết định universe.** IEF chỉ ~$9.5M/ngày đầu 2006: ngưỡng $50M sẽ loại IEF 42 tháng. Bản nháp dùng $5M.
4. **Survivorship:** 0 mã rời mẫu, nhưng 5 ETF được chọn năm 2026 → PIT Universe = FAIL (disclosed), kết quả tuyệt đối có thể lạc quan.
5. **Audit M1 (28/10):** 2 ngoại lệ cổ tức SPY gần như không ảnh hưởng (chênh 0.0034 USD ngày 17/12/2021; lỗi ngày chi trả nằm trong workbook của issuer, project không dùng pay date).

## Đang chờ

- **M1:** đưa file setup mới vào repo. `setup.yaml` hiện là **DRAFT**; 4 điểm sẽ theo M1: label theo tháng khớp lệnh, cash = 0, ngưỡng vol gate fit trên training fold, biến động tính bằng lợi nhuận số học.
- **M3:** `docs/preregistration.md` (giả thuyết + tiêu chí chọn mô hình) phải commit TRƯỚC khi chạy mô hình.

## Việc tiếp theo của M2

(Cập nhật 31/10: M1 đã ghép setup mới và chạy vòng development v3 trên nhánh `m1/outcomes-20261030`.)

1. Khôi phục snapshot trên máy M2 từ RAR của M1; `verify_snapshot.py` phải đạt.
2. Đóng điểm dữ liệu còn treo: pay date + số tiền cổ tức của SPY (SSGA), QQQ (Invesco), IEF/TLT (iShares); giải thích 2 ngoại lệ SPY; xác nhận không có split 2006–2023; công bố giới hạn vintage.
3. Đưa snapshot cho M4/M5 qua kênh riêng của nhóm; hỗ trợ khi lỗi liên quan dữ liệu.
4. PDF Section 3, 4 (hạn 18h 05/11).

## Dữ liệu đầu vào: snapshot đóng băng và bản tải mới (cập nhật 31/10)

**Chạy mô hình và chạy lại (M1, M4, M5) chỉ dùng snapshot đóng băng**: 5 CSV trong `data/raw/development/`, chia sẻ trong nhóm, KHÔNG qua GitHub. Trước khi chạy:

```bash
python scripts/verify_snapshot.py
```

Phải in `Snapshot verified.` (hash tham chiếu: `results/data_quality/audit_20261028/01_input_manifest.json`, trùng `receipt.json` của M1). Nếu báo `DIFFERS` hoặc `MISSING`: chép lại 5 CSV từ bản chung của nhóm, KHÔNG tải mới.

**Tải mới chỉ để kiểm tra nguồn**, không thay snapshot (Yahoo đổi `Adj Close` mỗi khi có cổ tức mới, nên không bản tải sau nào trùng byte với snapshot):

```bash
python scripts/download_development.py
python scripts/check_rerun.py
```

Bản tải vào `data/raw/downloads/<giờ UTC>/`, không bao giờ ghi vào `data/raw/development/`. `check_rerun.py` báo `stable_sha256` (mọi cột trừ Adj Close) có khớp M2-01 không. Mỗi lần chạy ghi một file mới trong `results/data_quality/reruns/`; hai file gốc `five_development_access.json` và `windows_rerun.json` không bao giờ bị ghi đè.

**Ghi nhận:** ngày 30/10, bản script cũ (PR #3) đã ghi bản tải mới đè lên 5 CSV snapshot trên máy M2. Dữ liệu dùng cho mô hình không đổi (panel và `stable_sha256` giữ nguyên), nhưng máy M2 phải chép lại snapshot từ bản RAR M1 giữ. Lỗi này đã được sửa ở đây.

## Cập nhật 31/10/2026 (chiều)

| Việc | File | Kết quả chính |
|---|---|---|
| Đối chiếu cổ tức với issuer | `results/data_quality/distributions/` (PR #6) | 548 sự kiện khớp; Yahoo thiếu 2 khoản (QQQ 21/09/2020, TLT 01/11/2012); có bảng pay date |
| Notebook 03 – label, bảng feature | `notebooks/03_labels_features.ipynb` | Tái tạo đúng bảng tháng của M1; ~2.9 ETF độc lập/tháng; 4 cặp feature |ρ| > 0.8 |
| Notebook 04 – triage 5 cổng | `notebooks/04_triage.ipynb`, `results/tables/triage_5gates_M2.csv` (R0031) | Khớp triage của M1; không feature nào qua BH; IC của `mom_252_skip21` ≈ 0 trong 2007–2009 |
| Notebook 06 – chi phí, benchmark, rủi ro (code) | `notebooks/06_backtest_risk.ipynb`, `results/figures/fig_*.png` | Kill-switch chốt cứng: cắt nửa vị thế từ 2015 (76% số ngày); "vách đá" chi phí 10→15 bps là do kill-switch; M4 viết phần chữ |
| Test của M1 trên Windows | — | 27/27 pass với lightgbm 4.7.0, optuna 5.0.0 |

## Cập nhật 05/11/2026

| Việc | File | Trạng thái |
|---|---|---|
| PDF Section 3 và 4 | `docs/pdf/section3_data.docx`, `docs/pdf/section4_features.docx` (nguồn: `docs/section3_data.md`, `docs/section4_features.md`) | Xong, chờ M3 ráp |
| Triage: nhãn, kiểm tra top-3, DAG | `notebooks/04_triage.ipynb`, `results/tables/mechanism_checks_top3.csv`, `results/figures/dag_top3.png` (R0032) | Xong; M3 xem lại DAG |
| Regime slice theo Sharpe và drawdown | `notebooks/06_backtest_risk.ipynb`, `results/figures/fig_regime_slice.png` | Xong |
| TODO dữ liệu | `notebooks/02_data.ipynb`, `results/data_quality/download_manifest.json` | Đã kiểm tra ngày niêm yết và SPY 13/10/2008; ngày đổi mã QQQQ chính xác chưa có nguồn gốc |
| README | `README.md` | Đã bỏ kết luận "do nền tảng" về LightGBM |

Còn mở ngoài phần M2: M1 quyết định 2 khoản cổ tức Yahoo thiếu và việc dùng `pay_dates.csv`; M4/M5 chạy lại độc lập.
