# Kiểm toán 6 bước — dữ liệu RAR, 28/10/2026

Kết luận: đủ phù hợp làm dữ liệu đầu vào development có điều kiện; chưa chứng nhận mọi giá trị chính xác hoặc PIT đầy đủ. Không thay đổi RAR, repo nhóm hoặc mở holdout.

1. **Khóa đầu vào — đã làm:** SHA-256 RAR,6CSV và panel trong01_input_manifest.json. Đây là bằng chứng snapshot tại lúc kiểm toán, không thay thế timestamp tải gốc. Raw giữ nguyên trong vùng làm việc, không phát hành lại trong gói này.
2. **Kiểm tra toàn bộ dòng — đã làm:**22645dòng,5mã×4529phiên; calendar XNYS không thiếu/dư. Không duplicate, thiếu/nonpositive OHLC, sai high/low, volume âm/0. Không return close-to-close vượt ngưỡng cảnh báo20%; điều này không chứng minh giá đúng.
3. **Nguồn độc lập — một phần:** Raw→panel khớp8trường/return. Đối chiếu issuer SPY72sự kiện có1lệch amount vượt.001USD và1ngoại lệ payable date trước record date. Phải kiểm tra lại workbook gốc trước khi dùng; không đoán sửa ngày. Các trường hợp còn lại chưa đối chiếu toàn lịch sử bằng nguồn độc lập. Hai lần tải Yahoo không phải hai nguồn độc lập.
4. **PIT — đã lập ma trận, chưa đóng gate:** xem04_information_availability_EN.md. Thiếu vintage lịch sử/pay-date/announcement evidence; IRX publication timing chưa xác minh. Archive gate/log-return, label21phiên và cash-rate khác setup M1 đã chốt. Không gọi archive pipeline là phiên bản mới.
5. **Pipeline — kiểm tra từng phần đạt:**3prefix tests tại2010/2015/2020,15manual momentum checks (3ngày×5mã). Test này kiểm tra feature code trong RAR đã đọc; không chứng minh tính đúng của mọi feature hoặc toàn bộ engine. Revised label/preprocessing/execution pipeline cần tích hợp và chạy riêng; không tạo báo cáo PASS giả cho phần chưa chạy.
6. **Tái lập — nội bộ đạt một phần:** tính lại độc lập8trường từ raw khớp panel; chưa phải một người khác clean-clone tái lập. Báo cáo Windows trong RAR là bằng chứng nhóm cung cấp, không phải lần chạy do kiểm toán viên thực hiện.

## Các việc cần đóng tiếp

- M2: xác minh full corporate actions và raw units; lấy thời điểm tải, source/hash manifest gốc; giải thích1ngoại lệ SPY amount và1ngoại lệ pay-date.
- M1: tích hợp monthly labels/folds và engine theo setup mới; tuyệt đối không lấy archive labels21phiên làm target mới. Không dùng IRX khi contract cash0.
- M3: lưu lịch sử quyết định và ngoại lệ; không ghi ngược thời gian.
- M4/M5: chạy clean-clone độc lập sau khi pipeline mới hoàn chỉnh; lưu environment,commands,input hashes,output comparison vàexit codes.

## Nguồn đã dùng

Dữ liệu người dùng: ml4t-etf-momentum.rar. Issuer SPY extract đã lưu từ https://www.ssga.com/us/en/individual/resources/documents/etf-dividend-distributions ; workbook gốc https://www.ssga.com/library-content/products/fund-data/etfs/us/spdr-etf-historical-distributions.xlsx . Independent exchange calendar: exchange_calendars4.13.2/XNYS. Không tải giá mới, không tiếp xúc holdout.
