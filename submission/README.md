# Kaggle notebook

Mở file `.ipynb` trong thư mục release được ghi ở `FIRST-RELEASE.md`.

1. Kaggle Code → New Notebook → File → Import Notebook.
2. Thêm competition **Smart Buildings Competition** trong Add Input.
3. Chọn CPU, Internet Off và giữ notebook Private.
4. Run All để kiểm tra public example; Save Version → Save & Run All để tạo version.
5. Khi version chạy thành công, chọn Submit vào đúng cuộc thi và đội.

Notebook tự chứa code policy; không cần upload zip, tải GitHub hoặc cài package qua mạng.
`code.zip` và manifest dùng để lưu phiên bản và đối chiếu. Bộ chấm chính thức nhận
`TransferPolicy` qua inference server và tự tạo đầu ra; không tự dựng CSV/parquet thay nó.

## Build và kiểm tra

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py submission/build_release.py --preset baseline --output-dir artifacts/sb/r01-baseline
& $py submission/preflight.py artifacts/sb/r01-baseline
```

Giữ nguồn và giấy phép starter-kit. Kết quả local chỉ phục vụ chọn ứng viên.
Điểm Kaggle, ID submission và tình trạng ba thành viên phải xác nhận trên tài khoản của nhóm.
Kiểm tra sớm hạn gộp đội: tài liệu kế hoạch đang ghi nhận các mốc thời hạn khác nhau.
