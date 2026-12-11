# DSR, PIT và Windows: kết quả kiểm tra bổ sung

## Những gì đã làm

**DSR.** Tôi đã kiểm tra phép tính bằng ví dụ công bố của Bailey và López de Prado, sau đó tính độ nhạy trên 2.727 lợi nhuận ngày development 2013–2023. Với giả định số thử nghiệm độc lập hiệu dụng lần lượt là 4, 10 và 33, kết quả minh họa lần lượt là 0,974; 0,934; 0,857. Số thử nghiệm thực tế chưa được xác định, bốn chiến lược có tương quan và công thức không tự xử lý mọi phụ thuộc chuỗi thời gian. Vì vậy đây **không phải DSR chính thức**, không phải xác suất kiếm lời trong tương lai. Nguồn công thức: https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf.

**PIT.** Đã so sánh 9 mốc từ 2010 đến 2025: tại mỗi mốc, 20 feature của cả 20 ETF khớp khi tính trên prefix và khi tính trên toàn bộ snapshot hiện có. Điều đó giúp kiểm tra feature không phụ thuộc các dòng tương lai tại 9 mốc được thử. Nó không chứng minh Yahoo đã công bố cùng giá trị vào thời điểm lịch sử, không xác nhận đầy đủ split/cổ tức, và không sửa thiên lệch chọn 20 ETF hồi cứu. PIT đầy đủ vẫn chưa đạt.

**Windows.** Trên Windows Server 2025 x64, Python 3.13.17 và LightGBM 4.6.0, 480 dự báo với đầu vào cố định khớp Mac với sai khác tuyệt đối lớn nhất 0; danh sách ETF chọn cũng khớp ở 24/24 kỳ. Chạy thêm 16 kiểm thử giả lập và công thức, tất cả đạt. Đây là kiểm tra inference với model và feature đã cố định, chưa phải tái lập toàn bộ dữ liệu, huấn luyện, lệnh và NAV trên Windows. [Xem lần chạy](https://github.com/adtl1210/ml4t-etf-momentum/actions/runs/48700509230).

Lần Windows đầu thất bại vì Git đổi ký tự xuống dòng trong file model làm hash không khớp. Đã thêm `.gitattributes` giữ nguyên byte model, rồi lần chạy thứ hai đạt. Không thể suy ra lỗi ký tự xuống dòng là nguyên nhân của sai khác Windows–Mac cũ trong pipeline đầy đủ.

## Khi trình bày

Có thể nói: “We tested model inference on Windows with the same saved models and exact feature inputs; predictions and selections matched. We have not independently reproduced the complete training and account pipeline.”

Không gọi mẫu 2024–2025 là sealed holdout nguyên vẹn, không báo một giá trị DSR giả định như số chính thức, và không gọi prefix test là bằng chứng PIT toàn phần. Report và slide đã giữ các giới hạn đó. Thêm tên nhóm và kiểm tra lại file trước khi nộp.
