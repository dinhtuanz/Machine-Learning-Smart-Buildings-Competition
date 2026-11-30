# Lịch thực hiện Smart Buildings cho ba thành viên

Lịch gồm 10 ngày từ **30/11 đến 09/12/2026** theo giờ Việt Nam. Bảy ngày **30/11–06/12** dành cho vòng đầu. Ba ngày **07–09/12** dành cho vòng cải tiến hoặc xử lý các lượt chạy còn chờ. [Phân công và mục lục mã](README.md)

**Hạn nội bộ đề xuất là cuối ngày 02/12 để xác nhận đủ ba người trong cùng đội Kaggle.** Bản chụp cấu hình ngày 29/11 ghi mốc vào và gộp đội là **06:59:59 ngày 04/12** giờ Việt Nam. Thành viên 3 xác minh hạn chính thức trong SB-K01. [Phiếu SB-K01](KAGGLE.md#sb-k01) · [Kaggle Overview](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/overview)

## Vòng đầu từ 30/11 đến 06/12

| Ngày | Thành viên 1 · Policy | Thành viên 2 · Đánh giá | Thành viên 3 · Kaggle |
| --- | --- | --- | --- |
| **1 · T2 30/11** | **SB-P01** · Đưa `pid_water` vào `TransferPolicy` với preset `baseline`. Kiểm tra action khớp từng phần tử và chạy CLI trên hai layout. | **SB-E01** · Khóa môi trường và hash manifest. Xác nhận 20 cặp `dev`, 10 `holdout`, 5 `screen` và 2 `smoke`. Chạy smoke và regression, kiểm tra chéo SB-P01. | **SB-K01** · Xác minh đội, hạn, quota, notebook mẫu và schema đầu ra. Bàn giao `kaggle_contract.json` để mở SB-K02. |
| **2 · T3 01/12** | **SB-P02** · Triển khai `precondition` theo lịch. Kiểm thử cả sưởi và làm lạnh, tín hiệu thiếu, trace chuyển lịch và hành vi baseline. | **SB-E02** · Viết runner `run` theo SB-E01 và SB-P01. Lưu manifest, summary, thời gian và ba thành phần phạt. Đối chiếu `pid_water` với `baseline` trên hai layout. | **SB-K02** · Dùng contract và baseline đã xác nhận để viết trình đóng gói, manifest checksum và notebook riêng chạy CPU, tắt Internet. |
| **3 · T4 02/12** | **SB-P03** · Triển khai `fan_reset` và `precondition_fan`. Kiểm thử tăng, giảm và reset áp theo từng AHU, cùng áp đầu vào economizer. | **SB-E02** · Hoàn thiện `compare` và `--resume`. Kiểm thử cặp thiếu, sai hash, action lỗi và số bước. Bàn giao runner cùng kết quả smoke đối chứng. | **SB-K01/SB-K02** · Xác nhận đủ ba người trong đội. Build pilot hai lần để đối chiếu hash và chạy preflight trên hai layout. Mở **SB-K03** ngay khi pilot đạt và có quyền nộp. |
| **4 · T5 03/12** | **SB-P03** · Chốt commit, chạy regression và smoke đủ bốn preset. Giao tên, cấu hình và hash preset cho TV2. | **SB-E03** · Chạy 5 ca × 4 preset ở 1.152 bước. Nếu thiếu bước có người, chạy lại cả bảng ở 2.016 bước. Khóa `shortlist.json` gồm baseline và tối đa hai ứng viên rồi mở **SB-E04**. | **SB-K03** · Kiểm tra đầu ra notebook, nộp đúng version khi được ủy quyền và lưu submission ID. Nếu baseline đã được chấm và đạt đích public, chuyển sớm sang **SB-K06**. |
| **5 · T6 04/12** | **SB-P04** · Chuẩn bị test so action mặc định với preset tường minh. Kiểm tra chéo kết quả SB-E04 và đối chiếu đúng revision trước khi chốt. | **SB-E04** · Chạy đủ 10 cặp `holdout` × 8.640 bước cho từng preset trong shortlist. Chọn theo điểm trung bình chưa làm tròn, dùng ca tệ nhất để phân định khi hòa. Chạy thêm 20 cặp `dev` cho preset thắng để hoàn tất bảng 30 cặp và `selection.json`. | **SB-K03/SB-K04** · Theo dõi điểm baseline và ghi thời gian chấm thực tế. Chuẩn bị preflight bản phát hành để chạy ngay khi TV1 bàn giao SB-P04. |
| **6 · T7 05/12** | **SB-P04** · Đặt preset mặc định theo lựa chọn đã nghiệm thu. Kiểm tra action khớp với preset tường minh, chạy smoke hai layout và bàn giao `submission/selection.json`. | **SB-E04/SB-P04** · Chạy lại cặp thiếu hoặc lỗi nếu cần. Đối chiếu đủ 30 cặp của preset thắng, hash nguồn và quyết định preset trước khi bàn giao cho TV3. | **SB-K04 → SB-K05** · Build từ đúng preset, kiểm tra manifest và chạy offline từ chính gói sẽ nộp. Sau preflight, nộp sớm khi có quyền hoặc xác minh lượt chấm hợp lệ của đúng gói đã có. |
| **7 · CN 06/12** | **SB-P04/SB-P05** · Xử lý sai lệch phát hiện khi kiểm gói. Nếu có bằng chứng cần cải tiến, dùng log `dev` để khoanh vùng nguyên nhân cho vòng sau. | **SB-E04** · Bàn giao bảng điểm, ba thành phần phạt và ca xấu nhất. Nếu mở SB-P05, cung cấp các ca `dev` và số liệu đối chứng cần phân tích. | **SB-K05/SB-K06** · Đối chiếu điểm với notebook version, hash gói và submission ID. Lập bảng bản chính và dự phòng từ các lượt đã chấm. Nếu Kaggle còn chờ, lưu ID và trạng thái `IN_PROGRESS`. |

## Vòng cải tiến hoặc dự phòng từ 07/12 đến 09/12

| Ngày | Thành viên 1 · Policy | Thành viên 2 · Đánh giá | Thành viên 3 · Kaggle |
| --- | --- | --- | --- |
| **8 · T2 07/12** | **SB-P05** · Nếu SB-E04 cho thấy cần cải tiến hoặc điểm Kaggle còn trên mốc, chọn một nguyên nhân từ `dev`, tạo 1–2 biến thể, chạy smoke và `screen`, rồi khóa cấu hình ứng viên. | **SB-E05** · Sinh hai tòa nhà mới bằng seed cố định, tạo manifest 10 cặp với năm dải thời tiết. Chạy đối chứng khi nhận cấu hình đã khóa. | **SB-K05/SB-K06** · Theo dõi lượt còn chờ, xử lý lỗi có thể sửa trong phạm vi quyền và quota. Cập nhật bảng các phiên bản đã chấm. |
| **9 · T3 08/12** | **SB-P05/SB-P04** · Kiểm tra chéo SB-E05 và chuẩn bị test preset mặc định. Chốt preset mới khi có quyết định và đủ bằng chứng. | **SB-E05** · Hoàn tất 10 cặp × 8.640 bước cho bản đang dẫn đầu và ứng viên. Nếu ứng viên thắng, chạy đủ bảng 30 cặp trước khi bàn giao `selection.json`. | **SB-K04/SB-K05** · Nếu đã nhận SB-P04 vòng mới, build, preflight và khởi động lượt chấm ngay khi có quyền để dành thời gian xử lý lỗi. |
| **10 · T4 09/12** | **SB-P04** · Hoàn tất kiểm thử và bàn giao hash cấu hình cuối nếu chọn preset mới. | **SB-E05** · Xác nhận đủ cặp và đúng phiên bản. Ghi quyết định giữ bản hiện tại hoặc chọn ứng viên, kèm nguồn bảng 30 cặp. | **SB-K06** · Bàn giao `submission/final_selection.json`, điểm, ID, hash và bản dự phòng. Ghi rõ lựa chọn nào đã được xác nhận trên Kaggle và lượt nào còn chờ. |

## Bàn giao và chốt điểm

TV2 kiểm tra chéo phần policy và Kaggle, TV1 kiểm tra chéo phần đánh giá. Cuối mỗi ngày, mỗi người cập nhật `docs/experiments/<MÃ>.md` với commit, cấu hình, đường dẫn bằng chứng và điều kiện bàn giao. Chỉ ghi `DONE` khi đủ tiêu chí nghiệm thu. [Quy trình thực thi](THUC-THI.md)

**Mốc điểm mặc định là Public Leaderboard ≤ `0.00950`.** Nếu baseline đã đạt mốc public trong SB-K03, TV3 có thể chốt SB-K06 theo đường ngắn. Khi đã đạt đích được giao, ghi `SKIPPED` cho SB-P05 và SB-E05 kèm bằng chứng. Chỉ điểm Kaggle đã chấm của đúng phiên bản và đúng bảng mới xác nhận đạt mốc. [Mục tiêu và thứ tự triển khai](README.md)

