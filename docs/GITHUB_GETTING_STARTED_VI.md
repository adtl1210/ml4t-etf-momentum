# Bắt đầu dùng GitHub cho nhóm Mac và Windows

Mục tiêu là một kho code chung, có lịch sử thay đổi và chạy lại được. Repo online đã được bạn tạo và clone về Mac. Chưa gửi lời mời hay tải bộ khởi đầu/dữ liệu lên trong bước chuẩn bị này.

## 1 Tạo tài khoản riêng

Mỗi người tạo tài khoản tại https://github.com/signup và xác minh email. Giữ mật khẩu riêng; nhóm chỉ cần trao đổi username. Bạn hoặc người code còn lại đứng tên sở hữu repo.

## 2 Cài GitHub Desktop cho hai người code

Tải từ https://desktop.github.com/download/ . Máy của bạn chọn Apple silicon; người còn lại chọn Windows theo bản được hỗ trợ. Đăng nhập tài khoản riêng trong Desktop. Ba bạn beginner có thể bắt đầu bằng trình duyệt.

## 3 Tạo repository chung trên web

Chủ repo chọn New repository, đặt tên đề xuất `ml4t-etf-momentum`, chọn Private, thêm README và Create repository. Tên này là đề xuất, chưa được tạo hay kiểm tra trùng. Giữ private trong quá trình làm; bảo đảm giảng viên được cấp quyền truy cập theo yêu cầu nộp.

## 4 Mời nhóm

Chủ repo vào Settings, phần Collaborators, chọn Add people và nhập username của từng người. Thành viên tự chấp nhận lời mời. Bạn tự thực hiện bước gửi mời; hướng dẫn này không gửi thay.

## 5 Clone về mỗi máy

Trong GitHub Desktop chọn File, Clone repository, chọn repo và một thư mục dễ tìm. Clone nghĩa là lấy một bản làm việc có liên kết với repo online. Mở thư mục đó trong PyCharm. Chỉ một người đưa cấu trúc starter vào repo rồi đồng bộ; người kia clone hoặc Fetch/Pull, không tự tạo một repo khác cùng tên.

## 6 Nhịp làm việc hằng ngày

Trước khi sửa, Fetch/Pull để nhận thay đổi mới. Mỗi nhiệm vụ code dùng một branch riêng, ví dụ `data-quality` và `models-baseline`. Sau khi sửa, xem Changes, chỉ chọn file cần chia sẻ, viết mô tả ngắn và Commit. Push để đưa commit lên GitHub. Tạo Pull Request để người code còn lại xem trước khi Merge vào main. Không force push khi chưa hiểu tác động.

Commit là lưu một mốc thay đổi ở máy; Push là gửi mốc đó lên GitHub; Pull là nhận thay đổi; Pull Request là đề nghị ghép phần việc vào bản chung. Report và PPT chỉ có một người giữ bản chính để giảm xung đột file Office.

## 7 Những file đưa lên

Đưa code, README, setup, dependency list, manifest chất lượng, ledger và tài liệu nhóm lên repo. Kiểm tra `.gitignore` trước commit. Không đưa `.venv`, cache, `.env`, API keys hay dữ liệu raw chưa rõ quyền chia sẻ. `.gitignore` không tự xoá file đã commit trước đó; nếu lỡ đưa thông tin nhạy cảm lên, báo ngay để xử lý.

## 8 Dấu hiệu đã làm đúng

Hai người code đều mở cùng URL repo, nhìn thấy cùng README và có thể nhận một thay đổi thử từ nhau. Chạy dữ liệu trên cả Mac và Windows rồi lưu log; tải được trên Mac không chứng minh Windows đã chạy được.

## Tài liệu chính thức

- GitHub Desktop: https://docs.github.com/en/desktop
- Tạo repo đầu tiên: https://docs.github.com/en/desktop/overview/creating-your-first-repository-using-github-desktop
- Mời collaborators: https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/inviting-collaborators-to-a-personal-repository

Nguồn đã kiểm tra ngày 20/10/2026. Giao diện có thể thay đổi; đối chiếu tài liệu chính thức nếu tên menu khác.

## Repo nhóm đã cung cấp

URL: https://github.com/adtl1210/ml4t-etf-momentum

Sau khi đăng nhập GitHub Desktop, chọn File > Clone repository > URL, dán URL trên và chọn Local path dễ tìm. Clone trước, sau đó chép các file BÊN TRONG thư mục etf-momentum-project của gói khởi đầu vào thư mục vừa clone. Không chép nguyên thư mục bao ngoài thành một tầng con. README mẫu trên GitHub có thể được thay bằng README dự án trong bộ khởi đầu. Chỉ commit và push sau khi xem danh sách thay đổi; không đưa dữ liệu raw, cache hay thông tin đăng nhập lên repo.
