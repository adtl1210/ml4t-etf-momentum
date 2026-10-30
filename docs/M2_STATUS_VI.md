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

1. Khi có setup của M1: sửa `setup.yaml`, `labels.py`, `cv.py`, `make_folds.py`, `backtest.py`, `features.py`; commit protocol chính thức.
2. Việc dữ liệu từ audit: đối chiếu cổ tức IEF/TLT (iShares), QQQ (Invesco); xác nhận không có split 2006–2023; `download_manifest.json`; giải thích 2 ngoại lệ SPY.
3. Sau preregistration của M3: triage (notebook 03, 04), rồi Rule → Ridge → LightGBM (notebook 05). Mọi lần chạy ghi ngay vào `results/run_log.csv`.

## Chạy lại từ đầu (từ thư mục gốc repo)

```bash
pip install -r requirements-data.txt
python scripts/download_development.py
python scripts/check_rerun.py
python scripts/build_dataset.py
python -m pytest -q tests
```

Mỗi lần chạy `download_development.py` và `check_rerun.py` ghi ra một file mới trong `results/data_quality/reruns/` (tên có ngày giờ UTC và hệ điều hành). Hai file gốc `five_development_access.json` (lần tải đầu trên Mac) và `windows_rerun.json` (M2-01) không bao giờ bị ghi đè. Khi chạy lại (M4, M5): commit file mới của mình trong `reruns/` làm bằng chứng, và so `stable_sha256` với bảng trong `windows_rerun.json`.
