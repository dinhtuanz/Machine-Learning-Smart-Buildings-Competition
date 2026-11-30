# Nộp baseline lên Kaggle

File: `pid_water_baseline.ipynb`. Đây là **pid_water gốc (4 K)**, chưa dùng biến thể
water reset 2 K trong `smart_buildings/baselines/transfer_policy.py`.

## Dùng trình soạn thảo Kaggle

1. Mở [trang Code cuộc thi](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/code), chọn **New Notebook**.
2. Trong menu **File**, chọn **Import Notebook** và upload `pid_water_baseline.ipynb`.
   Nếu muốn dán code, copy toàn bộ `pid_water_baseline.py` vào một code cell trống.
3. Ở **Input / Add Input**, thêm competition **Smart Buildings Competition**.
   Đăng ký và chấp nhận điều lệ bằng tài khoản của bạn nếu Kaggle yêu cầu.
4. Chọn CPU (**Accelerator: None**), **Internet: Off**, giữ notebook **Private**.
5. **Run All** để kiểm tra public example. Runner có thể cần nhiều phút để hoàn tất.
6. **Save Version -> Save & Run All**. Sau khi version thành công, chọn **Submit**
   từ notebook hoặc **Submit Prediction** tại trang cuộc thi rồi chọn version vừa chạy.

Mẫu giao diện chính thức:
[TransferPolicy Notebook](https://www.kaggle.com/code/ayushrai1114/transferpolicy-notebook).
Notebook của nhóm giữ cách gọi inference server như mẫu đó. Không tạo CSV thủ công,
không cài dependency qua mạng và không cần tải repo riêng tư khi chấm.

Nếu không thấy nút Submit, kiểm tra competition input, Internet Off, trạng thái version,
đăng ký cuộc thi và các thông báo xác minh tài khoản mà Kaggle hiển thị.
Điểm chính thức chỉ có sau khi Kaggle chấm submission; chạy local không xác nhận hidden score.

## Tạo lại file sau khi cập nhật starter-kit

```powershell
& .\.venv\Scripts\python.exe scripts/build_kaggle_baseline.py
```

Builder nhúng nguyên nội dung `pid.py` và `pid_plus.py`; chỉ bỏ import cục bộ giữa hai
module vì chúng đã ở cùng notebook. Wrapper `TransferPolicy` chuyển observation/action
trực tiếp cho baseline và không thay hệ số điều khiển.

## First pilot version

The selected screening pilot is exported as `smart_buildings_v1.ipynb`. See
`docs/experiments/FIRST-RELEASE.md` for its exact preset, paired screening results
and remaining validation. The original `pid_water_baseline.ipynb` remains available
for a separate reference submission. Neither notebook has an embedded leaderboard claim.
