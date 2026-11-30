# Kế hoạch triển khai Smart Buildings

Nhóm triển khai một policy HVAC dùng được trên các tòa nhà và thời tiết mới. Mục tiêu làm việc là **điểm Public Leaderboard ≤ 0.00950**. Nếu rubric của nhóm chỉ định Private Leaderboard hoặc độ chính xác khác, dùng tiêu chí đó khi xác nhận đích. Điểm local phục vụ lựa chọn policy. Khoảng 33% test được dùng cho public theo bảng xếp hạng. [Cách chấm Kaggle](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/overview) · [Leaderboard](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/leaderboard)

Nguồn triển khai là code do nhóm viết và starter kit của ban tổ chức. Ràng buộc của nhóm là không fork bài nhóm khác. Policy dùng observation, action spec và metadata mà giao diện chính thức cấp. Tên tòa nhà, tên dải thời tiết và seed trong tài liệu chỉ dùng để tổ chức đánh giá local. [Starter kit](https://github.com/smart-buildings-2026/starter-kit) · [Mô tả giao diện](https://smart-buildings-2026.github.io/competition/competition.html)

## Giao việc bằng một dòng

Mở repo này trong phiên AI có quyền đọc và làm việc trên workspace, rồi gửi yêu cầu theo mẫu.

> Hoàn thành SB-P02.

AI tra mã, kiểm tra đầu vào, làm phần kỹ thuật còn thiếu trong phạm vi công việc, kiểm thử và ghi hồ sơ nghiệm thu. Mỗi mã có vị trí lưu kết quả cố định. Có thể gửi lại cùng một mã để tiếp tục hoặc tái kiểm tra. Các mã nộp thật cần một phiên Kaggle có quyền phù hợp và ủy quyền của nhóm cho lần nộp. [Quy trình thực thi](THUC-THI.md)

## Điểm xuất phát ngày 29/11/2026

- Nhánh hiện tại và `main` có `transfer` dạng mẫu trả action toàn số 0. Bắt đầu từ `pid_water` trong starter kit. Điểm tham chiếu tính từ file đi kèm là `0.05414` trên 30 kịch bản local, 8.640 bước mỗi kịch bản. [TransferPolicy](../../smart_buildings/baselines/transfer_policy.py) · [PIDWaterResetPolicy](../../smart_buildings/baselines/pid_plus.py) · [Baseline returns](../../baseline_returns.json)
- Nhánh `feat/water-reset-policy` tại `071b52e` ghi lại biến thể chỉ chỉnh `RESET_FULL_K` từ `4.0` xuống `2.0`. Thử nghiệm bổ sung ngày 29/11 trên `building_train_8` cho thấy điểm ca lạnh giảm và điểm ca nóng tăng. [Kết quả và phạm vi đo](PHUONG-PHAP-DANH-GIA.md#ket-qua-tham-do)
- Bản chụp Public Leaderboard 12:44 giờ Việt Nam ngày 29/11/2026 ghi `0.00950` ở hạng 85–86 trên 573 đội. Đây là mốc tham chiếu tại thời điểm chụp. Nếu có bản cục bộ, xem `results/public-leaderboard-2026-11-29T054444Z.json`. [Leaderboard](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/leaderboard)

## Ba thành viên

| Vai trò | Chịu trách nhiệm | Bàn giao | Người kiểm tra chéo |
| --- | --- | --- | --- |
| Thành viên 1 · Policy | Giao diện `TransferPolicy`, biến thể điều hòa sớm, reset áp quạt, chốt preset | Code, kiểm thử action và cấu hình tái lập | Thành viên 2 |
| Thành viên 2 · Đánh giá | Bộ kịch bản, chạy A/B, tổng hợp điểm và lựa chọn trên tòa nhà giữ riêng | Manifest, score theo kịch bản, kết luận có bằng chứng | Thành viên 1 |
| Thành viên 3 · Tích hợp | Contract Kaggle, đóng gói offline, notebook, theo dõi lần nộp và chốt bản cuối | Gói tái lập, notebook version, submission ID và score | Thành viên 2 |

Đặt người thực hiện vào hồ sơ từng mã và áp dụng quy trình review hiện có của repo. [CONTRIBUTING.md](../../CONTRIBUTING.md)

<a id="ma-cong-viec"></a>
## Mục lục mã công việc

| Mã | Đầu ra chính | Phụ thuộc trực tiếp |
| --- | --- | --- |
| [SB-P01](POLICY.md#sb-p01) | `TransferPolicy` tương đương `pid_water` | Starter kit trong repo |
| [SB-P02](POLICY.md#sb-p02) | Preset `precondition` và kiểm thử lịch | SB-P01 |
| [SB-P03](POLICY.md#sb-p03) | Preset `fan_reset`, `precondition_fan` và kiểm thử áp quạt | SB-P02 |
| [SB-P04](POLICY.md#sb-p04) | Preset mặc định đã chốt và kiểm thử parity | SB-E04, hoặc SB-E05 cho vòng sau |
| [SB-P05](POLICY.md#sb-p05) | Biến thể vòng sau dựa trên thành phần phạt đo được | SB-E04 cùng kết luận cần cải tiến |
| [SB-E01](DANH-GIA.md#sb-e01) | Môi trường tái lập và xác nhận manifest kịch bản | Starter kit trong repo |
| [SB-E02](DANH-GIA.md#sb-e02) | Runner headless, scorer đối chứng và kiểm thử | SB-E01, SB-P01 |
| [SB-E03](DANH-GIA.md#sb-e03) | Bảng sàng lọc và shortlist có thể tái lập | SB-E02, SB-P03 |
| [SB-E04](DANH-GIA.md#sb-e04) | Đánh giá đầy đủ, bảng 30 kịch bản cho bản được chọn và quyết định preset | SB-E03 |
| [SB-E05](DANH-GIA.md#sb-e05) | Xác nhận vòng sau trên tòa nhà sinh mới | SB-E04, SB-P05 |
| [SB-K01](KAGGLE.md#sb-k01) | Contract Kaggle đúng phiên bản và trạng thái đội | Trang thi và nguồn chính thức |
| [SB-K02](KAGGLE.md#sb-k02) | Trình đóng gói, notebook riêng và preflight offline | SB-K01, SB-P01 |
| [SB-K03](KAGGLE.md#sb-k03) | Điểm Kaggle thật của baseline và hồ sơ lần nộp | SB-K02 và quyền nộp baseline |
| [SB-K04](KAGGLE.md#sb-k04) | Gói phát hành của preset đã chọn | SB-K02, SB-P04 |
| [SB-K05](KAGGLE.md#sb-k05) | Kết quả chấm của phiên bản phát hành | SB-K04 và quyền nộp bản phát hành |
| [SB-K06](KAGGLE.md#sb-k06) | Lựa chọn cuối và hồ sơ điểm, phiên bản, artifact | SB-K05, hoặc SB-K03 khi baseline đã đạt tiêu chí được giao |

## Thứ tự chạy ít công nhất

1. **Khởi động song song.** Thành viên 1 làm SB-P01, thành viên 2 làm SB-E01, thành viên 3 làm SB-K01. Chốt phiên bản simulator, bộ kịch bản và đích public/private ngay khi bắt đầu.
2. **Lấy điểm thật sớm.** Hoàn thành SB-K02 và chạy SB-K03 khi đã có quyền. Song song, triển khai SB-P02 và SB-P03, chuẩn bị SB-E02. Nếu baseline đã đạt đích public được giao, dùng SB-K06 để bàn giao bằng chứng đó. Nếu đích là lựa chọn cuối trên private, vẫn dùng đánh giá độc lập để chọn.
3. **Chạy theo thứ tự rẻ đến đắt.** SB-E03 dùng kịch bản phát triển để sàng lọc. SB-E04 thử đầy đủ các ứng viên trong shortlist trên tòa nhà giữ riêng. Thành viên 1 chốt preset qua SB-P04. Thành viên 3 chạy SB-K04 và SB-K05 từ đúng phiên bản đã đánh giá.
4. **Đóng vòng bằng điểm nguồn.** Khi kết quả public còn trên mốc, đọc thành phần phạt local và dùng SB-P05, SB-E05 rồi tái chạy các mã chốt/phát hành với phiên bản mới. SB-K06 tổng hợp các lần nộp hợp lệ, lựa chọn cuối và tình trạng đạt mốc theo nguồn điểm.

Xác nhận thời hạn tham gia, gộp đội, nộp và chọn bản cuối trong SB-K01. Bắt đầu lần nộp đủ sớm cho thời gian chấm quan sát được và một lần chạy lại nếu cần. [Kaggle Rules](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/rules)

## Tài liệu dùng chung

- [Quy trình AI và mẫu bàn giao](THUC-THI.md)
- [Môi trường, metric và hợp đồng dữ liệu đánh giá](PHUONG-PHAP-DANH-GIA.md)
- [Manifest kịch bản local phiên bản 1](scenarios-v1.json)
- [Phiếu policy](POLICY.md) · [Phiếu đánh giá](DANH-GIA.md) · [Phiếu Kaggle](KAGGLE.md)

