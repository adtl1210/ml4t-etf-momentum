# Chẩn đoán khác biệt Windows và macOS — 01/12/2026

## Phạm vi và trạng thái

Tài liệu đối chiếu kết quả development v3 của rổ 5 ETF, không phải kết quả của thiết kế final 20 ETF. Đọc GitHub main commit `2430f8f84f53b843fb2b156d26afc866607bd73f`, kiểm tra ngày 01/12/2026. Không truy cập hoặc tính kết quả holdout. Một lần chạy Windows do M2 cùng AI thực hiện, không phải xác nhận độc lập M4/M5. Không thay đổi output tham chiếu.

## Kết quả đã kiểm chứng từ các bảng trên GitHub

Lần Windows 10/11/2026 dùng Python 3.14.6 AMD64, LightGBM 4.7.0, NumPy 2.5.4, pandas 3.0.6 và các phiên bản requirements được ghi lại. Receipt Mac tham chiếu ghi Python 3.14.8 macOS arm64. Hai môi trường khác CPU/kiến trúc, bản Python và các nhị phân native; chỉ từ những khác biệt này không thể suy luận nguyên nhân cụ thể.

Windows `reproduce_m1.py`: process chạy xong exit 0; so sánh nghiêm ngặt exit 1, 12/63 CSV trùng byte. So sánh giá trị chỉ là diagnostic: 43/63 theo ngưỡng trong báo cáo, không phải sign-off. `monthly_dataset.csv` được đánh dấu khớp theo ngưỡng giá trị nhưng không giống byte; điều này không chứng minh từng float trong bộ nhớ bằng bit. Báo cáo M2 ghi panel content hash trùng và giá trị các cột Yahoo được dùng trùng; không chứng minh các intermediate feature float trong RAM trùng bit ở mọi bước.

| Mốc trong pipeline | Mac tham chiếu | Windows | Bằng chứng |
|---|---:|---:|---|
| Fold 2014 LightGBM trial 1, inner MAE | 0.03180402312517803 | 0.031882483392580006 | `value_comparison.json`, `inner_search.csv` dòng 41; giá trị Windows là first difference trong báo cáo |
| 2014-01-31, GLD prediction | 0.01601663579708368 | 0.015923224551963225 | báo cáo `predictions.csv` dòng 542 |
| 2014-02-28, weights | GLD 0.5 / QQQ 0.5 | GLD 0.5 / TLT 0.5 | báo cáo `targets.csv` dòng 145 |
| LightGBM_kill CAGR | 5.0286% | 1.3150% | headline development |
| LightGBM_kill Sharpe | 0.64765 | 0.26760 | headline development |
| LightGBM_kill stage cuối | 2 | 3 | headline development |

Ở các chỉ số headline Rule/Ridge có sai số float rất nhỏ (ví dụ Rule Sharpe 0.7720259641804839 so với 0.7720259641804844), không nên gọi là khớp bit chính xác. `value_comparison` là so sánh theo giá trị với ngưỡng, không phải phép chứng minh toàn bộ dữ liệu giống bit.

## Giải thích có bằng chứng và giới hạn

Một thí nghiệm đã ghi ngày 06/11 dùng cùng monthly CSV Mac, đọc với hai tùy chọn float khác nhau: chênh lệch đầu vào tối đa khoảng 2.22e-16 và target 9.72e-17; selected LightGBM trial và prediction đầu tiên thay đổi. Đây là bằng chứng model/selection có thể nhạy với nhiễu số học cực nhỏ. Thí nghiệm đó không chứng minh parser CSV gây lệch trong lần Windows hoặc Linux thực tế: lúc chạy pipeline gốc, monthly data được tạo trong bộ nhớ. Không đổi kết quả hoặc khẳng định đã xử lý tận gốc.

Cơ chế có thể là giá trị gần ngưỡng / khác phép tính làm thay đổi tree split, early stopping, thứ tự điểm số trial; điều này là giả thuyết cần chứng minh bằng log và in-memory tensors, không phải kết luận. Sau khi dự đoán và weights khác, account có thể có giao dịch/risk stage khác; bảng hiện tại cho thấy stage khác nhưng chưa có phân tích đầy đủ về đóng góp nhân quả của từng giao dịch.

## Việc tiếp theo

1. M2 tìm output Windows đầy đủ: tất cả bảng trung gian, receipt, input manifest, stdout/stderr, môi trường, model search trial params/iterations, hash panel. Không chạy hoặc xem holdout. Nếu không còn, ghi không còn, không bịa dữ liệu.
2. M1 chuẩn bị instrumentation sau khi nhóm duyệt: ghi fold 2014 exact order, dtype/shape, NaN/inf checks và SHA-256 byte chuẩn của arrays sau preprocessing ngay trước model.fit (X training, y training, X validation, y validation), cả predictions và chosen hyperparameters. Hàm hash phải quy định endian và layout, so sánh các mảng thực sự đưa vào model, không dùng CSV roundtrip như nguồn duy nhất. Snapshot số liệu chỉ chứa development, lưu riêng và bảo vệ dữ liệu theo quy định nguồn.
3. M4/M5 mỗi người clean-clone từ cùng commit, sử dụng cùng snapshot được xác minh và environment ghi đầy đủ (Python, arch, OS, gói, OpenMP/BLAS/native build, thread settings). Chạy cùng lệnh, lưu exit codes, receipts, input hashes, bit-fingerprints và kết quả, không sửa output để ép pass. So cùng nền tảng hai lần để kiểm tra độ ổn định nội bộ; khác nền tảng là phép kiểm tra riêng.
4. Đối chiếu theo thứ tự: mã/config/hashes và folds → matrix trước fit → hyperparameter/early stopping → predictions → targets/trades/stages. Nếu matrix khác bit, khoanh vùng tính feature/preprocess; nếu matrix trùng bit mà fitted outputs khác, điều tra build/native library và LightGBM settings. Không nói sửa xong cho tới khi rerun độc lập xác nhận.
5. Cho final 20 ETF: ghi riêng protocol mới, lập environment chuẩn và kiểm tra tái lập trước model selection/holdout. Không bê kết quả 5 ETF cũ thành kết quả final. Đảm bảo nêu rủi ro nếu chưa khắc phục; không chọn Windows hoặc Mac chỉ vì hiệu suất cao hơn.

Nguồn:
- https://github.com/adtl1210/ml4t-etf-momentum/blob/2430f8f84f53b843fb2b156d26afc866607bd73f/results/repro_M2_cleanvenv_20261110/value_comparison.json
- https://github.com/adtl1210/ml4t-etf-momentum/blob/2430f8f84f53b843fb2b156d26afc866607bd73f/docs/audits/HOLDOUT_READINESS_20261106_EN.md
- https://github.com/adtl1210/ml4t-etf-momentum/blob/2430f8f84f53b843fb2b156d26afc866607bd73f/results/repro_M2_cleanvenv_20261110/tables/headline.csv

## Bước M1 đã thực hiện ngày 01/12

Đã tạo helper prototype độc lập `experiments/repro_fingerprint/prefit_fingerprint.py` để hash byte chuẩn các mảng X/y và thứ tự metadata ngay tại bộ nhớ. Kiểm thử tổng hợp: cùng float, khác endian/layout cho hash như nhau; lệch một đơn vị float cho hash khác; đổi thứ tự rows làm hash metadata khác; từ chối ngày 2024 trở đi trong decision/label và từ chối NaN. Ba test tổng hợp chạy thành công trên Mac với NumPy 2.5.4. Không ghi giá trị X/y vào file, không kết nối pipeline, chưa chạy M2/Windows, không xác nhận provenance training hay fold chỉ bằng hash, không mở holdout. Cần review/tích hợp vào pipeline và rerun độc lập trước khi kết luận.
