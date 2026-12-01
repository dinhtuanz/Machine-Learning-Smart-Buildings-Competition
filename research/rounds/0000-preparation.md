# Báo cáo chuẩn bị · 01/12/2026

## Kết quả

Incumbent vòng 0001 là `pid_water` (`PIDWaterResetPolicy`), baseline tốt
nhất trong kết quả đi kèm. Bảng dưới dùng 30 kịch bản, 8.640 bước mỗi
kịch bản, với kết quả lịch sử từ commit `3bb6c326`.
Checkout này đã có các bản sửa occupancy, cân bằng năng lượng nước nóng
và trộn hồi gió sau commit đó. Để đánh giá candidate, dùng đối chứng chạy
lại dưới cùng benchmark hiện hành. [Dữ liệu baseline](../../baseline_returns.json).

| Baseline | Điểm local lịch sử |
| --- | ---: |
| `pid_water` | 0.05414130 |
| `fixed_setpoint` | 0.06591521 |
| `pid` | 0.06735578 |
| `bang_bang` | 0.22520252 |

Mục tiêu Kaggle **≤ 0.00950**. Điểm L4 theo benchmark hiện hành và hai
điểm Kaggle của dự án đang để trống trong [trạng thái](../state.json).
Phiên này chuẩn bị hạ tầng và số liệu incumbent cho vòng 0001.

## Đo incumbent hiện hành

L0 hoàn thành 3 kịch bản cho `pid_water` và 3 cho `bang_bang`. Cả sáu
lượt qua kiểm tra action contract, với chiều dài action khác nhau theo
layout. Chạy lại cùng lệnh đọc đủ sáu kết quả từ cache.

L1 hoàn thành 5 kịch bản × 1.152 bước của `pid_water`, trong 275 giây
với ba worker. Các thành phần dưới đây đã nhân trọng số reward, tính
trung bình trên mỗi bước.

| Kịch bản | Loss | Tiện nghi | Năng lượng | Carbon | Bước có người |
| --- | ---: | ---: | ---: | ---: | ---: |
| `building_train_1/fairbanks_1` | 0.23888962 | 0.08101877 | 0.06198298 | 0.09588787 | 313 |
| `building_train_2/phoenix_6` | 0.09531795 | 0.05744126 | 0.02801155 | 0.00986513 | 469 |
| `building_train_5/singapore_4` | 0.07291391 | 0.04559077 | 0.01922427 | 0.00809887 | 469 |
| `building_train_7/atlanta_8` | 0.04923197 | 0.04177282 | 0.00302664 | 0.00443251 | 466 |
| `building_train_4/denver_2` | 0.04299167 | 0.03772935 | 0.00213761 | 0.00312471 | 469 |
| Trung bình L1 | **0.09986902** | **0.05271059** | **0.02287661** | **0.02428182** | |

Fairbanks chiếm khoảng 48% tổng loss của năm kịch bản L1. Trên trace
864 bước ở đó, loss tích lũy trong thời gian vắng người là 31.93 trên
tổng 127.98, hoàn toàn từ chi phí năng lượng và carbon. Trace 864 bước
cho đúng cùng total reward `-127.98150822665775` với evaluator gốc trên
cùng kịch bản. Cửa sổ L1 và trace ngắn phục vụ chẩn đoán.

## Hướng kiểm chứng cho vòng 0001

| Cơ chế | Căn cứ | Tín hiệu cần đo |
| --- | --- | --- |
| Bật bơm nước nóng theo nhu cầu reheat | `pid_water` nối lệnh bơm với việc có AHU chạy, kể cả lúc chỉ làm lạnh | Giảm năng lượng và carbon ở các ca nóng. Kiểm tra loss tiện nghi ở vùng cần reheat đồng thời. |
| Điều chỉnh thời điểm tiền điều hòa | Incumbent kích hoạt phản hồi khi nhiệt độ ra ngoài band. Tiện nghi chiếm phần lớn loss ở bốn ca L1. | Dùng cờ lịch và xu hướng nhiệt để giảm regret khi bắt đầu có người. Đo cả phần chi phí tăng trước giờ đó. |
| Điều chỉnh nhiệt độ nước và airflow trong thời tiết lạnh | Fairbanks có tải chi phí và carbon cao. SAT có ít quyền điều khiển khi hỗn hợp ngoài trời và hồi gió đã quá lạnh. | Giảm năng lượng mỗi bước giữ ấm trong lúc vẫn giữ loss tiện nghi đủ 30 ngày. Kiểm tra bão hòa van và quạt qua trace. |
| Tách nhu cầu nóng và lạnh trong cùng AHU | Incumbent chọn hướng theo một vùng lệch band nhiều nhất. Các vùng cùng AHU có thể cần hai hướng khác nhau. | So loss khi nhu cầu ngược dấu cùng xuất hiện. Giữ nhánh xử lý độ lệch lớn để tránh phạt bậc hai. |

Các hướng trên là giả thuyết. Vòng 0001 cần xem trace phù hợp, chốt giả
thuyết và tiêu chí trước khi triển khai một candidate.
[Mã pid_water](../../smart_buildings/baselines/pid_plus.py) ·
[Hợp đồng policy](../../smart_buildings/baselines/transfer_policy.py).

## Nghiệm thu hạ tầng

- Python 3.12.16, phiên bản của 22 runtime dependency khớp `pyproject.toml`
  và `pip check` không báo phụ thuộc lỗi. Lệnh `uv lock --check --offline`
  không chạy được do Windows từ chối khởi động `uv.exe`. Phép đo dùng
  `.venv` đã có.
- Năm test nghiên cứu và tám test simulator/reward liên quan đã qua.
  Các test promotion dùng fixture riêng và kiểm tra không đổi incumbent
  khi thiếu dữ liệu, sai số bước hoặc holdout suy giảm vượt ngưỡng.
- Baseline source `304a338e4f20269430f067cd7e937bfa9e8537b648d20ad3511d0f9a4b623077`.
  Benchmark `2de94335a9b92bc4649a7bb0ccb5260a91b198f4b1b2e518d0dc12dae2a7a82a`.
  Kết quả L1 local ở `results/research/cache/2de94335a9b9/1152/`.
  Trace ở `results/research/0001/traces/building_train_1/fairbanks_1/`.
