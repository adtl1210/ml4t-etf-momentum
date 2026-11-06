# Trạng thái chuẩn bị holdout — 06/11/2026

**Chưa được mở holdout.** Nhóm chưa có freeze, chưa có hai kiểm tra M4/M5 đạt độc lập, và cần hoàn tất xác minh phơi nhiễm trước đó. Không một phần nào trong gói này là kết quả 2024–2025.

## Quyết định và bằng chứng đã có

- Điều phối viên chọn **giữ nguyên snapshot development**, công bố hai sự kiện cổ tức được M2 báo là thiếu: QQQ 21/09/2020 và TLT 01/11/2012. Không sửa dữ liệu và không đổi kết quả tham chiếu. Đây là quyết định của điều phối viên cho vòng hiện tại; M2/M3 và nhóm cần rà lại nguồn, giá/volume vintage, pay date và giới hạn trước khi duyệt freeze.
- Điều phối viên cho biết theo thông tin hiện có không ai dùng dữ liệu 2024–2025. Ledger GitHub đã ghi nhận request lịch sử, việc hiển thị dữ liệu sau 2023, adjusted-price ratio và kiểm tra do M2 báo cáo; chưa tìm thấy xác nhận riêng của từng thành viên hoặc notebook/cell gốc. Không tự nâng xác nhận này thành chứng nhận độc lập.
- Receipt M1 ghi 0 lần đánh giá holdout; kiểm tra artifacts cho thấy panel kết thúc 2023, nhãn cuối 01/12/2023, hash đầu vào khớp. Đây không xác nhận mọi hoạt động ngoài pipeline.

## Kiểm thử kỹ thuật bằng dữ liệu giả

Điều phối viên chọn tài khoản giả lập mới **100.000 USD**, vị thế và khoản phải thu bằng 0, risk stage 0 và high-water mark ban đầu 100.000 USD; không reset risk giữa 2024–2025. Tín hiệu lấy sau đóng cửa 29/12/2023, khớp dự kiến từ mở cửa 02/01/2024; dừng tại đóng cửa 31/12/2025, định giá vị thế còn lại và không ép bán đầu phiên cuối. Không lấy giá 2026 cho nhãn. Đây là lựa chọn thiết kế, chưa phải freeze; lịch trên được kiểm tra bằng metadata XNYS, chưa dùng giá holdout.

Các tests synthetic kiểm tra ranh giới entry/exit, purging theo label_end, cash 0 và vol gate, từ chối ngày holdout trong development labels, tài khoản mới và risk state không reset qua năm. Kiểm thử phát hiện engine cũ cần giá đóng cửa phiên trước để đặt lệnh phiên đầu và mặc định ép bán phiên cuối; hai tùy chọn mới đã được kiểm thử giả, giữ nguyên mặc định development. Bộ test riêng mô phỏng một lần đặt chỗ, chạy đồng thời và gián đoạn trên thư mục giả. Toàn bộ bộ test local 43/43 đạt trên Mac. Một lần chạy lại development từ bản clone cục bộ khớp byte 63/63, nhưng do cùng người và cùng máy nên không thay thế M4/M5. Dữ liệu giả dùng năm 2018–2020 và mã FAKE; không tải hay đọc giá thật 2024–2025. Các thử nghiệm này **không** triển khai runner holdout thật hoặc cơ chế khóa vận hành thực tế.

## Chẩn đoán LightGBM — phát hiện mới

Các thử nghiệm trên Mac chạy sau khi đã xem kết quả, chỉ dùng fold 2014 development, với setup và panel M1 khớp hash. Sáu lượt fit lại trong `m1_probe_log.md` là diagnostics phụ thuộc, không phải sáu mẫu độc lập và không dùng chọn mô hình.

| Đầu vào và cách đọc | Trial 1: iteration / MAE | Trial chọn | Dự đoán GLD đầu tiên |
|---|---:|---:|---:|
| Panel M1 trong bộ nhớ, thư viện chính giống M4 | 23 / 0.03180402312517803 | 1 | 0.01601663579708368 |
| Cùng file monthly CSV M1, pandas `float_precision=high` | 20 / 0.03188248339257998 | 0 | 0.015923224551963225 |
| Cùng file monthly CSV M1, `float_precision=round_trip` | 23 / 0.03180402312517803 | 1 | 0.01601663579708368 |
| M4 Linux run02 báo cáo | 20 / 0.031882483392580006 | 0 | 0.015923224551963225 |

Trong training fold 2014, hai cách đọc file monthly M1 khác tối đa khoảng `2.22e-16` ở một số feature và `9.72e-17` ở target, nhưng làm đổi early stopping và trial tốt nhất. Đọc monthly CSV M4 theo parser mặc định trên Mac cũng tái hiện trial/prediction đầu tiên của M4.

**Giới hạn:** pipeline thật của M4 tạo monthly dataset trong bộ nhớ, không huấn luyện từ file monthly CSV này. Do đó thí nghiệm chứng minh tính nhạy với sai số số học, chưa chứng minh đây là nguyên nhân duy nhất của M4. Một phép kiểm tra bổ sung đọc lại raw M1 bằng pandas 2.2.3 với hai chế độ parser vẫn chọn trial 1, cho thấy không thể quy ngay lỗi cho raw parser. Không sửa precision hoặc thay số tham chiếu theo kết quả này.

## Các bước còn chặn

1. M2 xác định notebook/cell request cũ; mỗi thành viên xác nhận những gì đã xem/đã dùng, nêu mức không chắc chắn. Đánh giá với giảng viên nếu không thể xác nhận tính độc lập của giai đoạn.
2. M2 và M3 hoàn tất tài liệu ngoại lệ nguồn; nhóm xác nhận chấp nhận giữ snapshot/giới hạn và ghi quyết định vào ledger.
3. M4 và M5 clean-clone độc lập, kiểm tra dữ liệu/hash, chạy bản đã chốt, lưu toàn bộ logs/output; M1 tiếp tục xử lý sai lệch LightGBM. M4 run02 vẫn NOT PASS. Ngưỡng so sánh theo giá trị chưa được nhóm phê duyệt chính thức.
4. M1/M2/M3/M4/M5 rà checklist, chốt Rule theo quy tắc đã ghi nếu không có thay đổi được phê duyệt; ghi rõ model/version, ngưỡng gate, cách cập nhật hằng năm, trạng thái tài khoản, lịch, chi phí, benchmark, nguồn dữ liệu, ngưỡng kiểm tra, commit và hashes. Freeze do nhóm xác nhận bằng biên bản; không đặt tag giả.
5. M1 cần thiết kế/kiểm thử runner một lần trước freeze theo protocol được duyệt, bao gồm điểm đầu/cuối năm, warmup, purge, cash, rủi ro, cơ chế chỉ một lần và phục hồi lỗi. `scripts/download_holdout.py` vẫn chỉ từ chối; chưa có runner thật.
6. Chỉ khi mọi gate được duyệt và runner được kiểm tra, thực hiện đánh giá đúng protocol, lưu provenance và báo cáo không retune. Nếu phơi nhiễm làm 2024–2025 không còn là đánh giá độc lập, cần thống nhất kế hoạch khác với giảng viên thay vì gọi mẫu này là untouched.
