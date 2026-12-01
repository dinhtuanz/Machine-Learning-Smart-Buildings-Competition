# Kế hoạch vòng 0001 · 01/12/2026

## Điểm xuất phát

- Checkout `3f534dfb`. Incumbent `pid_water` có source `304a338e4f20269430f067cd7e937bfa9e8537b648d20ad3511d0f9a4b623077`. Chạy bằng Python 3.12.16 với NumPy 2.0.2 và Numba 0.60.0.
- Benchmark `2de94335a9b92bc4649a7bb0ccb5260a91b198f4b1b2e518d0dc12dae2a7a82a`. Protocol `b98931d644d437c605d9794c19f98235b0be756e1f6cfda167352954ad8dd901`. Cache hiện hành có 5/5 ca incumbent L1 và 0/5 L2, 0/30 L4. Điểm local lịch sử `0.05414130` từ benchmark cũ. Trạng thái hiện chưa có điểm full local cùng benchmark và chưa có điểm Kaggle để đo khoảng cách đến mục tiêu `0.00950`.
- L1 incumbent trên 5 ca × 1.152 bước có mean loss `0.09986902`. Ba phần tiện nghi, năng lượng và carbon lần lượt là `0.05271059`, `0.02287661`, `0.02428182`. Fairbanks có loss `0.23888962` với tổng năng lượng và carbon `0.15787085`, chiếm khoảng 48% tổng loss của 5 ca. Tiện nghi chiếm phần lớn loss ở bốn ca còn lại. [Báo cáo chuẩn bị](../0000-preparation.md) · [Cache L1](../../../results/research/cache/2de94335a9b9/1152/).
- Trace Fairbanks 864 bước có 707 bước vắng người, đóng góp `31.93391` trên tổng `127.98151` loss tích lũy. Trong những bước vắng người, AHU thứ hai chạy 271 bước và lưu lượng đo được có lúc chạm `20 m³/s`. Nhiệt độ ngoài trời toàn trace trong khoảng `240.35–272.37 K`. Trace ghi lưu lượng và trạng thái quạt. [Tệp trace](../../../results/research/0001/traces/building_train_1/fairbanks_1/pid_water-304a338e4f20-864/trace.json).
- Trong simulator, quạt tiêu thụ điện theo tích lưu lượng và áp suất. Nhu cầu lưu lượng tại VAV tăng theo căn bậc hai của áp suất, có thêm trần lưu lượng AHU. Incumbent cho áp suất tiến tới `2.000 Pa` khi nỗ lực PI-D bão hòa, kể cả ngoài giờ. [Mã air handler](../../../smart_buildings/smart_control/simulator/air_handler.py) · [Mã VAV](../../../smart_buildings/smart_control/simulator/vav.py) · [Mã incumbent](../../../smart_buildings/baselines/pid_plus.py).

## Giả thuyết theo thứ tự ưu tiên

| Hạng | Giả thuyết và cơ chế | Dự đoán đo được | Điều kiện bác bỏ | Rủi ro chuyển giao |
| --- | --- | --- | --- | --- |
| 1 | Giới hạn áp suất quạt khi PID đang sưởi ngoài giờ tiện nghi, dựa trên hai cờ lịch sẵn có. Fairbanks có chi phí đáng kể trong các bước vắng người và có lúc đạt trần lưu lượng. | Năng lượng cộng carbon giảm rõ ở Fairbanks và loss tiện nghi tăng ít. | Hoãn hồi nhiệt làm tổng loss tăng vượt ngưỡng L1 hoặc L2. Mức giảm năng lượng cộng carbon dưới `0.00100` ở Fairbanks L2 làm mất bằng chứng cho cơ chế. | Quán tính nhiệt và tỷ lệ lưu lượng giữa các vùng có thể khác ở layout mới. Một giờ hồi nhiệt với áp suất đầy đủ có thể quá ngắn. |
| 2 | Tiền điều hòa theo cờ `comfort_mode_soon`. Tiện nghi chiếm đa số loss ở bốn ca L1. Nới điều khiển trước giờ làm dựa trên dải tiện nghi và nhiệt độ hiện tại. | Loss tiện nghi giảm ở giờ đầu có người, đủ bù chi phí trước giờ. | Loss chỉ dịch sang năng lượng hoặc carbon, hoặc thời điểm đạt dải tiện nghi ít thay đổi. | Khoảng báo trước 60 phút có thể phù hợp với một số khối lượng nhiệt và lịch occupancy. |
| 3 | Tách tín hiệu sưởi và làm lạnh theo từng AHU, dùng độ lệch từng VAV so với dải. Trung bình nhiệt độ của incumbent có thể che nhu cầu ngược dấu. | Tiện nghi cải thiện khi các VAV cùng AHU lệch band theo hai hướng. | Tiện nghi ít thay đổi hoặc mất nhiều chi phí do làm lạnh và reheat đồng thời. | Nhiều vùng chung AHU hoặc phân bố diện tích không đều làm thay đổi tín hiệu tổng hợp. |
| 4 | Điều khiển vòng nước nóng theo lệnh van reheat của các AHU đang chạy. Incumbent cho phép vòng nước bật khi có bất kỳ AHU hoạt động. | Giảm điện hoặc tổn thất bồn ở các khoảng chỉ làm lạnh, với ít thay đổi tiện nghi. | Chi phí không giảm đáng kể hoặc xuất hiện suy giảm tiện nghi khi bồn hồi nhiệt. | Phản ứng khác nhau giữa boiler có năng lượng tồn trữ và ASHP. |

## Candidate và tiêu chí

Chọn giả thuyết 1 vì có tín hiệu chi phí lớn và một biến điều khiển có thể cô lập. `r0001` dùng `pid_water` rồi chặn lệnh áp suất AHU ở `1.000 Pa` (`0.0` chuẩn hóa) khi AHU bật, lệnh SAT chuẩn hóa dương và cả `comfort_mode_now` lẫn `comfort_mode_soon` bằng 0. Lệnh SAT dương là dấu hiệu nỗ lực sưởi do PID xuất ra. `1.000 Pa` bằng nửa dải lệnh gốc và cao hơn sàn đang chạy `200 Pa`. Cờ `soon` giữ nguyên quyền điều khiển của PID trong một giờ trước khung tiện nghi. Dùng metadata để tìm các trường và vị trí action, với hành vi incumbent khi cờ lịch thiếu hoặc không hợp lệ.

- **L0** cần đủ 3 cặp × 24 bước và qua action contract.
- **L1** cần đủ 5 cặp × 1.152 bước. Dừng nếu mean delta lớn hơn `+0.00100` hoặc delta Fairbanks lớn hơn `+0.00400`. Nếu đạt giới hạn này, sang L2, kể cả khi giảm năng lượng cộng carbon ở Fairbanks dưới `0.00100` vì cửa sổ chỉ dài bốn ngày. Kiểm tra occupancy và cả ba thành phần.
- **L2** cần đủ 5 cặp × 8.640 bước. Sang L3 khi đồng thời đạt mean delta `≤ -0.00010`, ca xấu nhất có delta `≤ +0.00200` và Fairbanks giảm năng lượng cộng carbon `≥ 0.00100`. Luôn đọc thắng/hòa/thua cùng ba thành phần để phân tích.
- **L3/L4** áp dụng protocol. L3 cho phép tăng mean loss tối đa `max(0.00010, 2% loss incumbent)`. L4 cần 30 cặp hợp lệ và giảm full local tối thiểu `0.00001`. Giữ cùng hash candidate từ L2 đến L4 nếu qua ngưỡng.
