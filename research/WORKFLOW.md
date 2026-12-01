# Thực hiện một vòng nghiên cứu

Một yêu cầu vòng tiếp theo tương ứng với một candidate và một quyết định
nghiên cứu. Nếu có vòng đang dở, tiếp tục vòng đó theo kế hoạch đã lưu.
Cập nhật tiến độ khi phép chạy dài đang thực thi.

## 1. Khôi phục trạng thái và đo incumbent

Đọc [README](README.md), [protocol.json](protocol.json), [state.json](state.json),
[policies.json](policies.json), kế hoạch đang dở và báo cáo gần nhất. Quét
các báo cáo cũ theo cơ chế đang định thử để tránh lặp lại giả thuyết từng bị
bác bỏ. Đọc mã incumbent, hợp đồng policy và phần reward/HVAC liên quan.
Kiểm tra `git status --short` và `research.loop status`.

Dùng `diagnose --stage full` để tìm dữ liệu hiện hành. Nếu L4 còn thiếu,
xem L2, L1 hoặc chạy bổ sung L1 cho incumbent. Đọc kịch bản loss cao, phân
bổ tiện nghi/năng lượng/carbon và dấu hiệu theo khí hậu hoặc occupancy.
Chạy `trace` khi cần xác định thời điểm xảy ra loss, động học nhiệt hoặc
actuator bão hòa. Ghi dữ liệu đo, số bước và đường dẫn làm căn cứ.
Bảng baseline lịch sử giúp chọn chẩn đoán ban đầu.

## 2. Đề xuất 3–5 giả thuyết

Tạo `research/rounds/NNNN/plan.md` trước khi triển khai. Ghi hash incumbent,
benchmark, bằng chứng chẩn đoán và 3–5 giả thuyết. Với mỗi giả thuyết, viết
cơ chế, tín hiệu dự đoán, điều kiện bác bỏ và rủi ro chuyển giao. Xếp thứ
tự rồi chọn một thay đổi chính để có thể quy kết kết quả. Ghi tiêu chí đi
tiếp hoặc dừng cho L1 và L2 trước khi thấy kết quả candidate.

## 3. Triển khai candidate

Tạo `research/controllers/round_NNNN.py` với class có
`__init__(building_meta_data, action_spec)` và `get_action(obs)`. Đăng ký
`rNNNN` trong [policies.json](policies.json) theo mẫu `module:Class`.
Khai báo entrypoint và mọi file nội bộ hoặc model artifact mà hành vi phụ
thuộc, gồm cả file của policy cha. Kiểm tra shape từ metadata, giới hạn
action và đơn vị sensor. Policy được khởi tạo mới cho mỗi kịch bản. Tránh
trạng thái phiên chạy ở biến toàn cục.

Thiết kế một policy áp dụng cho mọi layout với quan sát và metadata được
giao. Các quyết định chỉ dùng thông tin sẵn có đến thời điểm tương ứng.
Giữ dữ liệu replay thời tiết trong simulator nghiên cứu, tránh nhận dạng
layout hay trạm theo dữ liệu ghi nhớ, và giữ nguyên phép đo chuẩn.

## 4. Chạy các cấp theo thứ tự

1. **L0.** Chạy `run` và `compare` cho cả hai policy. Sửa lỗi tích hợp
   nếu nguyên nhân rõ ràng rồi chạy bằng hash mới. Loss ở cấp này chỉ
   dùng để chẩn đoán, đặc biệt khi chưa có người trong tòa nhà.
2. **L1.** Kiểm tra dự đoán và tiêu chí đã ghi. Đọc số bước có occupancy
   và đối chiếu ba thành phần loss. Nếu tín hiệu yếu do cửa sổ ngắn,
   dùng L2 để kiểm chứng. Dừng sớm khi có căn cứ bác bỏ và ghi cấp chưa chạy.
3. **L2.** So loss đủ 8.640 bước trên 5 khí hậu. Xem số ca thắng/hòa/thua,
   ca xấu nhất và suy giảm theo thành phần. Áp dụng tiêu chí kế hoạch.
   Giữ nguyên hash candidate khi chuyển sang L3.
4. **L3.** Chạy đối chứng tòa nhà để riêng. Từ chối khi vượt ngưỡng suy
   giảm holdout trong protocol. Khi đạt, dùng cùng phiên bản cho L4.
5. **L4.** Kiểm tra đúng 30 cặp và tính score full local. Đọc delta
   theo trạm, ca xấu nhất, thành phần loss và latency policy. Nếu có nghi
   ngờ về số liệu, tái lập phép đo liên quan trước khi kết luận.

Nếu phiên chạy bị ngắt, đọc tiến độ và stderr, xử lý nguyên nhân có thể
khắc phục rồi chạy lại lệnh cũ. Cache giữ các kịch bản đã hoàn thành.
Nếu vướng blocker, cập nhật `report.md` với số liệu đã đo và lệnh tiếp tục.
Trạng thái vòng vẫn mở để prompt kế tiếp tiếp tục.

## 5. Ra quyết định và nghiệm thu

Promotion cần đủ L0–L4, điểm full local giảm ít nhất **0.00001** và mean
loss L3 tăng tối đa **max(0.00010, 2% loss incumbent ở L3)**. Đây là ngưỡng
ban đầu của repo. Nếu cần điều chỉnh protocol, ghi quyết định trước vòng
kế tiếp. Đọc các ca suy giảm lớn, xác minh đầu vào hợp lệ và xem ngân sách
runtime trước khi chấp nhận.

Viết `research/rounds/NNNN/report.md` với các mục dưới đây.

1. **Tóm tắt và quyết định** gồm incumbent trước/sau và lý do.
2. **Trạng thái đầu vòng và chẩn đoán** gồm hash, phiên bản, nguồn thực
   nghiệm, cụm loss lớn và khoảng cách đến mục tiêu theo từng loại điểm.
3. **Giả thuyết** gồm 3–5 ý, bằng chứng ban đầu và cách xếp hạng.
4. **Triển khai** gồm file, thay đổi chính, tham số và ablation nếu có.
5. **Kết quả theo cấp** gồm số cặp, số bước, hai score, delta tuyệt đối và
   tương đối khi mẫu số khác 0, loss thành phần, thắng/hòa/thua và runtime.
   Ghi ca suy giảm lớn nhất và các cấp dừng sớm cùng lý do.
6. **Nghiệm thu** gồm action contract, khả năng tái lập, đầu vào hợp lệ,
   hash bằng chứng và policy, điểm local và Kaggle hiện có, đường dẫn kết
   quả, quyết định và bài học cho vòng sau.

Sau khi lưu kế hoạch và báo cáo, đóng vòng với quyết định `accepted`
hoặc `rejected`. Công cụ tính lại evidence và chỉ đổi incumbent khi quyết
định chấp nhận qua đủ ngưỡng. Nếu còn thiếu điều kiện, xử lý và cập nhật
báo cáo trước khi đóng lại.

```powershell
& $py -m research.loop close --round 0001 --candidate r0001 --decision rejected --reason 'Giải thích dựa trên số liệu'
& $py -m research.loop status
```

Kiểm tra receipt và incumbent sau khi đóng. Giữ candidate và báo cáo bị
từ chối để truy vết. Trả báo cáo tiếng Việt trong cuộc trò chuyện với
kết luận, giả thuyết, kết quả theo cấp, lý do quyết định và link file.
Chỉ khởi động vòng tiếp theo khi người dùng gửi prompt tiếp theo.
