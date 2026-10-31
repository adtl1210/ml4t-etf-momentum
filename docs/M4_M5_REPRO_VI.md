# M4/M5 chạy lại độc lập

Chỉ xác nhận sau khi nhóm thống nhất code, protocol và snapshot đầu vào. Clone branch M1 vào thư mục mới; không ghi đè working tree đang có thay đổi. Cài requirements.txt trong môi trường riêng, đặt đúng 5 CSV đã đóng băng và so hash trong results/m1_v3/receipt.json. Không dùng IRX hoặc target 21 phiên.

Từ thư mục gốc repo:

```bash
python scripts/build_dataset.py
python -m pytest -q tests
python scripts/reproduce_m1.py --output results/repro_M4_run01 --operator M4
```

M5 dùng output và operator riêng. Script lưu environment, command, stdout/stderr, input hashes trong receipt, process exit code, comparison exit code và đối chiếu CSV với reference. Nếu exit code là 1, cần điều tra khác biệt giá trị; không sửa expected output để ép PASS.

Biên bản người chạy cần bổ sung: git commit, OS, thời gian thực tế, có clone mới không, người thực hiện và trợ giúp đã nhận. Script không tự chứng nhận độc lập. Lần clean-clone của cùng agent M1 chỉ là kiểm tra kỹ thuật, không thay thế M4/M5. Không chạy holdout để kiểm tra tái lập.

Bộ máy Mac hiện tại dùng OpenMP có sẵn. Đường dẫn runtime riêng của máy không phải yêu cầu portable; clean install trên Mac/Windows vẫn cần được kiểm tra.
