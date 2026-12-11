# Hướng dẫn sử dụng bản cập nhật final

Bản cập nhật ngày 11/12/2026 gồm report Word/PDF, 12 slide PowerPoint/PDF và bằng chứng phân tích hậu kiểm. Trước khi gửi, điền tên các thành viên, mã sinh viên và lớp; mở PowerPoint để kiểm tra hiển thị và tập trong 10 phút.

## Những phần vừa bổ sung

- Khôi phục mô hình năm 2024 và 2025: hash của mô hình và dữ liệu huấn luyện khớp receipt gốc. Mô phỏng LightGBM ở 5 bps tái hiện NAV và chuỗi lệnh gốc. Đây là kiểm tra cùng máy, không phải rerun độc lập Windows.
- Chạy thêm hai baseline momentum cùng engine, risk C và chi phí 5 bps trên kỳ đã quan sát: Rule + C lãi tổng 9,32%, TSMOM + C 8,47%, LightGBM + C 29,76%; SPY 47,01%, equal-weight 20 32,77%. Hai baseline được bổ sung sau lần đánh giá ban đầu, nên chỉ là so sánh hậu kiểm.
- Dựng lại dự báo hàng tháng và label hoàn tất để tính IC. LightGBM có IC trung bình 0,064 trong 23 tháng, khoảng tin cậy Newey–West 95% [−0,034; 0,162]. Khoảng này chứa 0 và chưa điều chỉnh cho việc chọn mô hình.
- Chạy lại account khi thay đổi chi phí 0–200 bps/chiều với các mốc đã ghi. Không chỉ thay lại phí trên lệnh cũ: tiền, lệnh, vị thế và trạng thái risk được mô phỏng lại. Mô hình kết thúc gần $100.000 trong khoảng 109,38–110,94 bps/chiều; đây là mốc hòa vốn so với vốn ban đầu, không phải so với SPY và không đảm bảo là nghiệm duy nhất.

## Các giới hạn cần nói với giảng viên

1. Dữ liệu 2024–2025 đã được mở, và quy ước split được sửa sau khi xem một phần dữ liệu, trước khi tính hiệu suất. Những phân tích mới tiếp tục dùng mẫu đó. Do đó không thể gọi kết quả là sealed holdout nguyên vẹn.
2. Chưa có chứng nhận dữ liệu Yahoo và danh sách ETF point-in-time đầy đủ; chưa có rerun độc lập Windows; sự khác biệt LightGBM giữa môi trường vẫn chưa được giải quyết.
3. Chưa tính DSR đáng tin cậy vì chưa thể kiểm kê chính xác số thử nghiệm độc lập/hiệu dụng. Các khoảng tin cậy không điều chỉnh cho toàn bộ quá trình lựa chọn.
4. No-buy, stop 20% và recovery của chiến lược LightGBM không kích hoạt trong kỳ. Không nói chúng đã gây ra drawdown thấp hơn. Các benchmark thụ động không được áp cùng risk overlay và có exposure khác.
5. So sánh chi phí và baseline là mô phỏng lịch sử, không bảo đảm kết quả có thể giao dịch ở tương lai. Tại cả tám mức phí được thử, NAV cuối của LightGBM thấp hơn hai benchmark thụ động; điều đó không chứng minh tương quan tại mọi mức phí chưa thử.

## Gợi ý trả lời câu hỏi của thầy

**Model có tốt hơn buy-and-hold không?** Trong giai đoạn đã quan sát, LightGBM có tổng lợi nhuận thấp hơn SPY và equal-weight; drawdown thấp hơn nhưng exposure và holdings khác. So với hai quy tắc momentum hậu kiểm, LightGBM cho lợi nhuận cao hơn; không thể coi điều này là kiểm định độc lập.

**Thầy hỏi về hòa vốn chi phí?** Với vốn ban đầu $100.000, mô phỏng lặp đặt mức kết thúc quanh $100.000 trong khoảng 109,38–110,94 bps cho mỗi chiều. Kết quả dùng cùng dự báo và dữ liệu đã xem; đây không phải ngưỡng đánh bại benchmark, không phải chi phí broker, và có thể không duy nhất do lệnh rời rạc và quy tắc risk.

**Vì sao DSR chưa có?** Hồ sơ cũ ghi 187 Ridge inner fits và 44 Optuna trials, một receipt khác ghi 33 calibration trials trong một run phát triển. Chúng thuộc các giai đoạn/đơn vị tính khác nhau, có thể phụ thuộc và trùng lặp; cộng chúng lại không tạo số chiến lược độc lập hợp lệ. Cần kiểm kê đầy đủ trước khi báo một DSR chính thức.

**Feature nào quan trọng?** Training split-gain của mô hình 2024 đứng đầu là tương quan SPY–IWM 63 phiên và phân vị biến động SPY. Mô hình 2025 đã được dựng lại khớp hash; hai feature này cũng đứng đầu nhưng thứ tự đổi. Training gain không chứng minh quan hệ nhân quả hay tầm quan trọng ngoài mẫu.

**Risk stage có tự học hoàn toàn không?** Không. Các bộ threshold được định trước; candidate C thay đổi theo trạng thái biến động SPY và ngưỡng vol được ước lượng từ training. Stop cứng 20% vẫn cố định.

## Sắp xếp 10 phút

Slides 1–3: 2 phút về câu hỏi, kết quả chính và thay đổi sau giữa kỳ; slides 4–7: 3,5 phút về dữ liệu, timing và risk; slides 8–11: 3 phút về hiệu suất, IC, phí và feature; slide 12: 1,5 phút về kết luận và giới hạn. Giữ 5 phút còn lại cho câu hỏi.
