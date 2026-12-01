# Nghiên cứu Smart Buildings

Mở repo trong Codex và nhắn **“Nghiên cứu vòng tiếp theo”**.
[AGENTS.md](../AGENTS.md) chuyển yêu cầu này thành một lượt theo
[quy trình nghiệm thu](WORKFLOW.md). Mỗi vòng có kế hoạch, candidate,
phép đo ghép cặp, quyết định và báo cáo tiếng Việt. Trạng thái nằm trong
repo để có thể tiếp tục từ cuộc trò chuyện mới trong cùng workspace.

## Bài toán và mục tiêu

Một policy điều khiển HVAC cho nhiều kích thước tòa nhà. Mỗi bước 5 phút
phát lệnh bật/tắt AHU và hệ nước nóng, cùng setpoint liên tục cho AHU, hệ nước
và VAV. Policy lấy kích thước, vị trí cảm biến và actuator từ metadata.
[Hợp đồng policy](../smart_buildings/baselines/transfer_policy.py) ·
[Mô tả của ban tổ chức](https://smart-buildings-2026.github.io/competition/competition.html).

Reward mỗi bước gồm tiện nghi 60%, chi phí năng lượng 20% và carbon 20%.
Loss mỗi kịch bản bằng `abs(total_reward) / 8640`. Điểm là trung bình đều
qua các kịch bản, càng thấp càng tốt. Toàn bộ 8.640 bước đều được tính.
Full local dùng 30 kịch bản công khai đi kèm repo. Mục tiêu **≤ 0.00950**
áp dụng cho điểm Kaggle và cần kết quả Kaggle để xác nhận.
[Cách tính điểm](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/overview).

## Môi trường local

Chạy từ thư mục gốc. Workspace Windows hiện có `.venv` dùng Python 3.12
và các phiên bản runtime trong [pyproject.toml](../pyproject.toml).

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m research.loop status
& $py -m pip check
```

Ở checkout mới, dùng `uv sync --locked --python 3.12 --extra dev` để dựng lại
môi trường. Trên Linux, dùng `.venv/bin/python` thay đường dẫn Windows.
Repo có extra `learned` cho hướng cần PyTorch.
Nếu dùng Python 3.12 và pip, tạo venv với `python -m venv .venv`, sau đó
chạy `& $py -m pip install -e '.[dev]'` và kiểm tra lại bằng `status`.

## Các cấp đánh giá

| Cấp | Lệnh `--stage` | Phạm vi mỗi policy | Vai trò |
| --- | --- | --- | --- |
| L0 | `smoke` | 3 kịch bản × 24 bước | Kiểm tra constructor, shape, dtype, giá trị hữu hạn và giới hạn actuator |
| L1 | `screen` | 5 kịch bản × 1.152 bước | Quan sát 4 ngày, xem độ phủ occupancy và ba thành phần loss |
| L2 | `dev` | 5 kịch bản × 8.640 bước | Kiểm định đủ 30 ngày trên 5 trạm thời tiết |
| L3 | `holdout` | Toàn bộ 5 kịch bản của `building_train_8` × 8.640 bước | Kiểm tra chuyển giao sang layout để riêng khi tuning |
| L4 | `full` | Toàn bộ 30 kịch bản × 8.640 bước | Đo điểm full local và ra quyết định promotion |

[protocol.json](protocol.json) ấn định kịch bản và ngưỡng. L3 dùng một
tòa nhà trong bộ công khai. Việc dùng lại qua nhiều vòng làm giảm tính
độc lập. Chỉ mở L3 sau khi chốt candidate và tiêu chí vòng. Khi cần tìm
nguyên nhân lỗi, tái hiện trên dữ liệu phát triển hoặc sinh layout bổ sung.

## Lệnh nghiên cứu

```powershell
# Xem phép đo đã có và kịch bản còn thiếu của incumbent
& $py -m research.loop diagnose --stage screen

# Sau khi đã viết và đăng ký r0001 trong policies.json
& $py -m research.loop run --stage smoke --policies pid_water r0001 --jobs 2
& $py -m research.loop compare --stage smoke --candidate r0001

# Chạy đối chứng dài hơn sau khi smoke đạt
& $py -m research.loop run --stage screen --policies pid_water r0001 --jobs 2
& $py -m research.loop compare --stage screen --candidate r0001

# Chẩn đoán một kịch bản bằng dữ liệu từng bước
& $py -m research.loop trace --policy pid_water --scenario building_train_1/fairbanks_1 --steps 864
```

Thay `pid_water` bằng incumbent từ `status` ở các vòng sau. `run` mặc định
dùng hai worker. Tăng `--jobs` theo CPU và RAM thực đo, giảm khi có thiếu bộ
nhớ. Báo cáo runtime sau từng cấp trước khi ngoại suy. Lượt full có thể
mất nhiều giờ tùy máy và số worker.

Mỗi kịch bản hoàn thành ghi một `summary.json` trong
`results/research/cache/<benchmark12>/<steps>/<building>/<weather>/<policy>-<source12>/`.
Hash benchmark bao gồm simulator, evaluator, cấu hình, thời tiết và phiên
bản môi trường. Hash policy bao gồm entrypoint và các file khai báo.
Chạy lại cùng lệnh sẽ tiếp tục phần thiếu. L4 dùng lại dữ liệu ở L2 và L3.
Giữ code của hai policy và benchmark cố định trong lúc chạy.

`compare` kiểm tra đủ đúng các cặp, cùng số bước và cùng benchmark. JSON
so sánh nằm ở `results/research/<vòng>/<cấp>.json`. Delta là candidate trừ
incumbent. Kết quả dương nghĩa là loss tăng. `trace` lưu CSV reward,
occupancy, nhiệt độ vùng và log AHU trong thư mục `traces` của vòng.
Cache và CSV được Git bỏ qua. Lưu số liệu thiết yếu trong báo cáo.

Khi chạy L4, có thể đối chiếu scorer đi kèm repo. Lấy 12 ký tự đầu của hash
benchmark và source từ `status` hoặc `diagnose`, rồi dùng
`python score_leaderboard.py results/research/cache/<benchmark12>/8640 --policy <policy>-<source12> --expect 30`.
Kiểm tra scorer in **over 30 scenarios**. Baseline lịch sử scorer in ra
lấy từ [baseline_returns.json](../baseline_returns.json).

## Bàn giao

- [Trạng thái](state.json) lưu incumbent, điểm full local cùng benchmark,
  điểm Kaggle đã quan sát và lịch sử quyết định.
- [Báo cáo chuẩn bị](rounds/0000-preparation.md) ghi dữ liệu ban đầu cho vòng 0001.
- [Quy trình](WORKFLOW.md) mô tả cách chạy trọn một vòng và nội dung báo cáo.
- [Nghiệm thu Kaggle](SUBMISSION.md) hướng dẫn ráp controller vào notebook.
