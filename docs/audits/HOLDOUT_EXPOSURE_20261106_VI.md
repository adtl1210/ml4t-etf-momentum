# Kiểm tra phạm vi phơi nhiễm holdout — 06/11/2026

**Kết luận hiện tại:** có báo cáo về một request dữ liệu qua năm 2025 và một số thông tin điều chỉnh giá có chứa ảnh hưởng của các khoản phân phối sau 2023. Chưa có bằng chứng đã đánh giá mô hình trên 2024–2025, nhưng cũng chưa đủ để chứng nhận mọi thành viên hoàn toàn không thấy dữ liệu holdout. Không dùng tài liệu này làm phê duyệt freeze.

## Đã kiểm tra trực tiếp

1. Bản panel M1 v3 được lưu có 22.645 dòng, ngày 03/01/2006–29/12/2023; SHA-256 panel khớp `results/m1_v3/receipt.json`. Cả năm CSV development trên máy M1 khớp hash receipt.
2. Bảng dự đoán M1 có quyết định cuối 31/10/2023, nhãn cuối kết thúc 01/12/2023. Receipt ghi `holdout_evaluations = 0`. Script chạy M1 từ chối panel có ngày từ 01/01/2024. Các kiểm tra này xác nhận phạm vi của artifacts v3 đã kiểm tra, không chứng nhận mọi thao tác ngoài pipeline.
3. Script build panel không dùng `Adj Close`; nó dùng OHLC và các khoản phân phối theo ex-date từ dữ liệu development. Guard từ chối ngày từ 2024. Điều này giảm một đường rò rỉ đã biết, không chứng nhận toàn bộ dữ liệu nguồn là PIT đầy đủ.
4. Notebook `00_load_development_data.ipynb` tại commit `0b076cc` và notebook `02_data.ipynb` tại các commit `8618eca`/`e8c2452` được kiểm tra phần code: chúng có giới hạn hoặc guard trước 2024. Chúng không xác định được notebook/cell sớm hơn được mô tả trong Entry 8. Không mở bảng giá holdout để làm audit này.
5. M2 đã khôi phục Entries 7–8 vào ledger sau khi tích hợp M3 vô tình bỏ sót; M3 đã so nội dung khôi phục với commit `a32f03c` và xác nhận nguyên văn. `results/run_log.csv` vẫn có R0001–R0032.

## Khai báo và bằng chứng cần phân biệt

- **Request qua 2025 — M2 báo cáo:** Entry 8 nói ngày 27/10 một cell notebook sớm yêu cầu dữ liệu đến 31/12/2025, chỉ in các dòng đầu tháng 01/2007 và file từ request đó không được dùng cho model, metric hay backtest. Chưa xác minh được tên notebook, semantics ngày cuối, dữ liệu thực trả về, cache hoặc các thao tác ngoài repo. Request không đồng nghĩa đã xem kết quả chiến lược holdout.
- **Nguồn cổ tức — M2 báo cáo:** workbook nhà phát hành có các dòng sau 2023, phần lớn được lọc trong bộ nhớ. Nhật ký ghi ba khoản phân phối SPY năm 2026 đã hiển thị lúc kiểm tra thủ công. Đây không phải kết quả chiến lược 2024–2025, nhưng là tiếp xúc với dữ liệu sau kỳ development.
- **Điều chỉnh gián tiếp:** M2 ghi tỷ lệ `Adj Close / Close` tại cuối 2023 đã được công bố, còn cột `Adj Close` có trong CSV snapshot gửi M4/M5. Giá điều chỉnh quá khứ của Yahoo có thể phản ánh phân phối sau 2023, nên đây là thông tin gián tiếp; panel M1 không dùng cột này.
- **File tạm chưa rõ:** M2 ghi từng thấy `data/raw/etf_prices.csv` trên máy M2 rồi không còn thấy; nội dung và quan hệ với request chưa được xác định. Không coi giả thuyết về file là sự thật.
- **Scan GitHub — M2 báo cáo:** audit ngày 06/11 nói đã quét nội dung repo/historic branches theo cách che số và không thấy giá, lợi nhuận, nhãn, dự đoán hoặc NAV 2024–2025 trong repo. M3 đã đọc báo cáo này nhưng chưa độc lập lặp lại toàn bộ scan; Git không cho biết mọi thứ mọi người đã xem trên máy cá nhân.
- **Ý kiến điều phối viên:** ngày 06/11, người điều phối cho biết theo hiểu biết của mình chưa ai xem kết quả hay hiệu suất chiến lược 2024–2025 trước khi chọn Rule. Đây chưa phải xác nhận độc lập của từng thành viên.

## Cần làm tiếp

1. M2 cung cấp tên notebook, cell, ngày giờ và mô tả `start/end`, kết quả hiển thị, file/cache và downstream của request; không cần gửi giá hoặc kết quả holdout vào chat.
2. Mỗi thành viên xác nhận riêng đã/chưa xem giá, biểu đồ, lợi nhuận hoặc hiệu suất mô hình 2024–2025 trước các quyết định; ghi mức không chắc chắn và thời điểm.
3. Kiểm tra metadata, hashes và code lineage để xác định file tạm và nguồn panel; không in các con số holdout. M3 ghi lịch sử thực tế, không ghi ngược ngày.
4. Nhóm trao đổi với giảng viên nếu phạm vi phơi nhiễm chưa rõ hoặc nếu có người đã xem hiệu suất. Khi có kết luận, chốt kế hoạch đánh giá phù hợp; không tự gọi lại 2024–2025 là mẫu hoàn toàn mới nếu bằng chứng không hỗ trợ.

Nguồn: `results/research_ledger.md` Entries 5, 7–8 và mục restored disclosure; `docs/section3_data.md`; `results/m1_v3/receipt.json`; `scripts/build_dataset.py`, `scripts/run_m1.py`, và notebook code được nêu trên. Kết quả kiểm tra độc lập chỉ áp dụng các artifacts M1 local có hash khớp receipt.
