# Hướng dẫn sử dụng bộ tài liệu final

- Report: bản Word để chỉnh sửa, bản PDF để kiểm tra và nộp. Gồm 15 trang nội dung chính, một trang bìa và hai trang phụ lục. Tên và mã số năm thành viên đã được điền; kiểm tra yêu cầu nộp của lớp trước khi nộp.
- Slide: bản PowerPoint có thể chỉnh sửa và bản PDF xem nhanh, gồm 12 slide. Phần ghi chú thuyết trình nằm trong PowerPoint.
- Kiểm kê: 116 tệp tìm được, 83 hash duy nhất; hồ sơ gồm 231 lượt model-fold ở thiết kế 5 ETF, 55 lượt model-fold và 132 lượt risk-candidate-fold ở thiết kế 20 ETF. Những số này có phụ thuộc và trùng với hồ sơ khác, không được cộng thành số thử nghiệm độc lập cho DSR. Có thể còn thử nghiệm không được lưu.
- DSR: các giá trị trong report là phân tích độ nhạy với số thử giả định, không phải DSR chính thức. Chưa khôi phục được đầy đủ lịch sử lựa chọn và số thử độc lập.
- PIT: SEC EDGAR và thông báo của tổ chức phát hành hỗ trợ đối chiếu sự kiện riêng lẻ; chưa tìm được nguồn miễn phí được xác minh cung cấp đủ lịch sử PIT/vintage cho cả 20 ETF. Mã chọn dữ liệu as-of chỉ là prototype kiểm thử trên dữ liệu giả lập, chưa tích hợp hay xác minh nguồn.
- Windows: theo yêu cầu, không thực hiện lần chạy lại mới. Lần kiểm tra cũ khớp 480 dự báo với đầu vào cố định và 24 tập lựa chọn ETF, cùng 16 kiểm thử giả lập/công thức; không phải chạy lại toàn bộ pipeline.
- Giai đoạn 2024–2025 đã được xem và có sửa quy ước sau khi truy cập dữ liệu, nên chỉ trình bày là đánh giá khám phá, không gọi là holdout còn nguyên niêm phong. Không khẳng định model có lợi thế lợi nhuận so với buy-and-hold.

Xem báo cáo chi tiết và nguồn: docs/final_project/trial_inventory_and_pit_sources_20261211.md trong repository.
