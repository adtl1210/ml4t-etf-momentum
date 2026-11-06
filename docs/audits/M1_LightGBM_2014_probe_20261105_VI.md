# M1 — kiểm tra LightGBM fold 2014

Kết luận: trên Mac Apple Silicon, đổi riêng LightGBM 4.7.0 thành 4.6.0 **không tái hiện sai lệch M4**. Đây là một phép thử cô lập, chưa xác định được nguyên nhân cuối cùng và chưa làm cho rerun M4 đạt.

| Thử nghiệm | LightGBM | Optuna | Trial tốt nhất | Trial 1 vòng tốt nhất | Trial 1 MAE | Dự đoán GLD 31/01/2014 |
|---|---:|---:|---:|---:|---:|---:|
| M1 kiểm tra | 4.7.0 | 5.0.0 | 1 | 23 | 0.03180402312517803 | 0.01601663579708368 |
| M1 kiểm tra | 4.6.0 | 5.0.0 | 1 | 23 | 0.03180402312517803 | 0.01601663579708368 |
| M4 Linux run02 | 4.6.0 | 4.8.0 | 0 | 20 | 0.031882483392580006 | 0.015923224551963225 |

Hai lần thử M1 có cùng bốn trial và giá trị tương ứng. Chúng dùng cùng Python 3.14.8, macOS arm64, NumPy 2.5.4, pandas 3.0.6, scikit-learn 1.9.1, Optuna 5.0.0, cùng panel hash `2732a1b838ee028736ae34d36086f90090e2827c138e33f107fcecaaa7472bcf` và setup hash `7a1fb0d8733f3a8218190d89d87774868eb532fc22e01ba1bcb8dc019e58ea15`. Bản 4.6.0 cài vào thư mục riêng, không sửa môi trường 4.7.0.

Phép thử không cô lập hệ điều hành, kiến trúc, binary, Python, NumPy, pandas hoặc scikit-learn. Optuna khác phiên bản nhưng bốn tổ hợp tham số ở fold 2014 của M4 giống M1; điểm lệch xuất hiện ở đánh giá trial 1 và số vòng dừng. Không thể kết luận riêng một thư viện gây lỗi. So sánh mới chỉ cho fold 2014, không chứng minh các fold khác khớp.

Tiếp theo M4/M5 clean-clone branch `m1/repro-executed-setup-20261105` commit `184cdf6bbf3a30f866ce1591688ea252ec637535`, dùng raw snapshot đúng hash và Python/thư viện được pin khi nền tảng hỗ trợ. Ghi chính xác những pin cài được, thư viện thực sự import, hệ điều hành và full outputs; so sánh fold 2014 trước. Nếu kết quả vẫn khác, giữ nguyên artifacts và cô lập các thay đổi môi trường. M3 ghi phép thử này và tám account replay M4 vào ledger theo thời điểm thật. Không freeze hoặc chạy holdout khi chưa qua gate.

Các JSON là kết quả thực tế; `probe_log.md` ghi trước khi thực hiện hai lần chạy diagnostic. Không gọi các lần fit này là thử nghiệm độc lập hoặc dùng chúng để chọn model.
# Post-result M1 diagnostic

2026-11-05T08:38:02.385957+00:00 — Before execution: replay 2014 inner fold, using same panel and setup, Optuna and dependencies, comparing LightGBM 4.7.0 with 4.6.0 on the same Mac. Each run repeats 17 Ridge and 4 LightGBM inner fits plus two final fits; diagnostics only, not independent trials or model selection. No holdout. Preserve outcomes; M3 must append this entry to ledger with actual time.
