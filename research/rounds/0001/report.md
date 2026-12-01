# Nghiệm thu vòng 0001 · 01/12/2026

## Tóm tắt và quyết định

Vòng đang chạy L2. Incumbent đầu vòng là `pid_water`. Candidate `r0001` đã đạt tiêu chí L0 và L1. Tại L1, loss trung bình giảm `0.00218162` (2,18%), toàn bộ mức giảm đến từ ca Fairbanks.

## Trạng thái đầu vòng và chẩn đoán

- Checkout `3f534dfb`, Python 3.12.16, NumPy 2.0.2 và Numba 0.60.0. `pip check` qua.
- Benchmark `2de94335a9b92bc4649a7bb0ccb5260a91b198f4b1b2e518d0dc12dae2a7a82a`. Protocol `b98931d644d437c605d9794c19f98235b0be756e1f6cfda167352954ad8dd901`.
- Source incumbent `304a338e4f20269430f067cd7e937bfa9e8537b648d20ad3511d0f9a4b623077`. Đầu vòng có đủ 5 ca L1, chưa có kết quả L2 hoặc L4 hiện hành. Điểm local lịch sử `0.05414130` từ commit `3bb6c326`. Trạng thái chưa có điểm Kaggle public/private, nên chưa xác định khoảng cách Kaggle đến `0.00950`. [Báo cáo chuẩn bị](../0000-preparation.md) · [Trạng thái](../../state.json).
- Fairbanks chiếm khoảng 48% tổng loss của L1 incumbent. Trong trace incumbent Fairbanks, 707/864 bước vắng người đóng góp `31.93391` trên tổng `127.98151` loss. AHU thứ hai chạy 271 bước vắng người, có lúc chạm `20 m³/s`. Ở bốn ca L1 còn lại, tiện nghi chiếm phần lớn loss. [Trace incumbent](../../../results/research/0001/traces/building_train_1/fairbanks_1/pid_water-304a338e4f20-864/trace.json).

## Giả thuyết

1. **Giới hạn áp suất quạt khi sưởi ngoài giờ tiện nghi.** Chọn vì chi phí Fairbanks tập trung và có thể đo tác động của một thay đổi actuator.
2. **Tiền điều hòa theo cờ lịch.** Có thể giảm loss khi người bắt đầu đến, với chi phí chạy thiết bị trước giờ.
3. **Tách nhu cầu sưởi và làm lạnh trong một AHU.** Nhiệt độ trung bình có thể che độ lệch trái dấu giữa các VAV. Việc bật đồng thời có thể tăng chi phí làm lạnh và reheat.
4. **Bật vòng nước nóng theo nhu cầu reheat.** Có thể giảm tổn thất khi chỉ làm lạnh, tùy đặc tính hồi nhiệt của nguồn nước nóng.

Cơ chế, điều kiện bác bỏ, rủi ro chuyển giao và ngưỡng L1/L2 được ghi trước khi triển khai. [Kế hoạch](plan.md).

## Triển khai

`r0001` gọi `pid_water` rồi giới hạn áp suất lệnh của từng AHU đang chạy khi effort sưởi dương. Khi hai cờ `comfort_mode_now` và `comfort_mode_soon` đều bằng 0, trần là `1.000 Pa` (`0.0` chuẩn hóa). `comfort_mode_soon` là cờ lịch trước 60 phút. Candidate lấy cờ và vị trí action từ metadata, dùng hành vi incumbent khi cờ thiếu hoặc không hợp lệ. So sánh ghép cặp đo tác động của thay đổi này. [Controller](../../controllers/round_0001.py) · [Đăng ký policy](../../policies.json).

## Kết quả theo cấp

Delta là loss candidate trừ loss incumbent. Các thành phần loss đã nhân trọng số reward. Số bước tính trên mỗi ca mỗi policy.

| Cấp | Cặp × bước | `pid_water` | `r0001` | Delta | Tương đối | Thắng/hòa/thua | Thời gian chạy mới |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| L0 | 3 × 24 | 0 | 0 | 0 | — | 0/3/0 | 15,2 giây, 3 worker |
| L1 | 5 × 1.152 | 0.09986902 | 0.09768740 | −0.00218162 | −2,18% | 1/4/0 | 203,9 giây, 5 worker |

| Cấp | Thành phần | `pid_water` | `r0001` | Delta |
| --- | --- | ---: | ---: | ---: |
| L0 | Tiện nghi / năng lượng / carbon | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| L1 | Tiện nghi | 0.05271059 | 0.05302093 | +0.00031034 |
| L1 | Năng lượng | 0.02287661 | 0.02172905 | −0.00114756 |
| L1 | Carbon | 0.02428182 | 0.02293742 | −0.00134440 |

- **L0** có 0 bước có người ở cả ba ca. Đọc lại đủ 6 kết quả từ cache khi chạy cùng lệnh. [So sánh L0](../../../results/research/0001/smoke.json).
- **L1** có số bước occupancy bằng nhau giữa hai policy ở cả năm ca. Theo thứ tự Fairbanks, Phoenix, Denver, Singapore và Atlanta là 313, 469, 469, 469 và 466. Fairbanks giảm từ `0.23888962` xuống `0.22798150`. Delta tiện nghi `+0.00155171`, năng lượng `−0.00573780` và carbon `−0.00672202`. Bốn ca còn lại hòa, do đó ca xấu nhất có delta `0`. [So sánh L1](../../../results/research/0001/screen.json).
- **Runtime policy** L0 trung bình trên các ca là `0,469 → 0,314 ms/bước`, cực đại `1,299 → 1,067 ms`. L1 trung bình `0,580 → 0,543 ms/bước`, cực đại `5,785 → 12,504 ms`. Các lượt incumbent L0/L1 lấy từ cache của phiên chuẩn bị, với tải chạy khác nhau.
- **L2** lần chạy đầu với 10 worker gặp lỗi cấp phát từ NumPy và SuperLU trên nhiều ca của cả hai policy. Chạy lại phần thiếu với 3 worker sau khi pool đầu kết thúc. Các kịch bản, số bước, source và benchmark giữ nguyên. Trace bổ sung cũng gặp lỗi cấp phát khi chạy cùng pool đầu.

## Nghiệm thu

- Evaluator kiểm tra shape theo metadata, dtype `float32`/`int32`, giá trị hữu hạn và biên action ở mọi bước. Kiểm tra trực tiếp với metadata của hai layout và quan sát kiểm soát xác nhận áp suất của 4 và 9 AHU tương ứng bị chặn đúng điều kiện. Chế độ làm lạnh và các ca bật cờ lịch giữ action như parent.
- Năm test nghiên cứu cùng 3 subtest và 13 test reward/simulator đã qua. Các lệnh chạy L0/L1 dùng đúng kịch bản, horizon, simulator và reward hiện hành.
- Source candidate `8b6af10380ef6d0a69ab489374a4ab2225539aa4eb81ac36562e17910c4a3473`.
- SHA-256 bằng chứng L0 `92d8db9a080bdc3afe5af1ef953f9b3df0a08894051e560c0ab6afac2c7a7a7d` và L1 `2dd094503758e43574a3b9c3daba38ad2fe122a0592edfac93d29987c742a2e4`.

Lệnh tiếp tục L2 từ cache nếu phiên chạy bị ngắt.

```powershell
& .\.venv\Scripts\python.exe -m research.loop run --stage dev --policies pid_water r0001 --jobs 3
& .\.venv\Scripts\python.exe -m research.loop compare --stage dev --candidate r0001
```
