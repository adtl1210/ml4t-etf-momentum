# Trạng thái nhiệm vụ M1

| Việc | Bằng chứng | Trạng thái |
|---|---|---|
| M1-01 setup và M1-02 folds | setup.yaml; results/folds.csv | Đã ghép và chạy development; chưa freeze |
| M1-03 cấu trúc và bằng chứng commit | branch m1/revised-protocol-20261030; e75f432 trước v3 replay | Commit local có thật; không gọi là trước mọi kết quả lịch sử |
| M1-04 labels và M1-05 CV | src/etfmom/labels.py, cv.py; tests/test_monthly_protocol.py | Đã kiểm thử; monthly, cash 0 |
| M1-06 costs và M1-07 engine | costs.py, backtest.py, kill_switch.py | Đã chạy; dividend cash release chưa xác minh |
| M1-08 Rule, M1-09 Ridge, M1-10 LightGBM | results/m1_v3/tables | 11 outer folds; không đổi dấu/tune theo outer |
| M1-11 prediction sang trades | tables/headline.csv; *_trades.csv | Đã chạy base và so sánh risk overlay |
| M1-12 phần chữ notebook | notebooks/01_setup, 05_models | Đã chuẩn bị; cell đọc artifact sẽ được kiểm tra |
| M1-13 leakage | results/leakage_checks_M1.md; audit.json | Timing tests đạt; source vintage chưa đạt đầy đủ |
| M1-14 inference | inference.py; tables/inference.csv | Block CI và DSR sensitivity; chưa có Neff được xác nhận |
| M1-15 holdout | scripts/download_holdout.py | KHÓA; chờ data/freeze/independent checks |
| M1-16 headline và notebook 07 | results/tables/headline.csv; notebooks/07_results | Development hoàn thành; holdout để trống |
| M1-17 sửa lỗi tái lập | scripts/reproduce_m1.py | Công cụ có; M4/M5 chưa xác nhận độc lập |
| M1-18 Section 2 và M1-19 Section 5 | docs/pdf/*.docx | Bản development cho M3 ghép, chưa là báo cáo cuối có holdout |
