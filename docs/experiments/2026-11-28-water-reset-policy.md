# Water-reset policy variant: smoke test 288 bước

## Phạm vi nhiệm vụ người 1

- Nhánh: `feat/water-reset-policy`.
- Commit triển khai: `ae6ec8d422c384bfa8fa2c0bedb5814f661acb36` (`Add water-reset policy variant`).
- Policy: `TransferPolicy`, đăng ký sẵn dưới tên `transfer`.
- Nguồn: kế thừa `PIDWaterResetPolicy` (`pid_water`); giữ nguyên baseline để người 2 đánh giá độc lập.
- Thay đổi điều khiển duy nhất: `RESET_FULL_K = 2.0`, thay cho `4.0` của baseline.

## Giả thuyết và công thức

Với độ thiếu nhiệt trung bình của các vùng là `s` K, thành phần demand của water reset
đổi từ `s / 4` thành `s / 2`. Policy vẫn lấy giá trị lớn hơn giữa demand và air-side
saturation, cộng thành phần integral có gain mặc định bằng 0, rồi giới hạn trong `[0, 1]`.
Nhiệt độ nước cấp vẫn nằm trong khoảng 310–350 K và action chuẩn hóa trong `[-1, 1]`.
Không tăng nhiệt nước khi điều khiển gốc không gọi sưởi.

Giả thuyết: tăng đáp ứng nước cấp khi các vùng thiếu nhiệt sẽ giảm thời gian hồi phục.
Nếu saturation đã chi phối thì thay đổi demand có thể không làm action khác đi.
Chưa có bằng chứng biến thể này tốt hơn baseline; không điều chỉnh hệ số theo kết quả hai run này.
Không dùng building ID, weather label hay seed để chọn hành vi policy.

## Môi trường và lệnh tái lập

Windows x64, Python 3.12.15, NumPy 2.0.2, Numba 0.60.0. Runtime dependency được cài
theo các pin trong `pyproject.toml` bằng editable install; không dùng `uv.lock` làm
nguồn tái lập cho run này vì lockfile hiện chưa đồng bộ. Không có thành phần ngẫu nhiên
mới; dùng hai training scenario có sẵn và trạng thái khởi tạo mặc định.

Chạy từ thư mục gốc repo trong PowerShell:

```powershell
$py = ".\.venv\Scripts\python.exe"
$env:MPLBACKEND = "Agg"
& $py -m unittest smart_buildings.baselines.transfer_policy_test
& $py -m smart_buildings.evaluate --policies transfer --buildings building_train_1 --weathers fairbanks_1 --steps 288 --results-dir results/person1-water-reset-288
& $py -m smart_buildings.evaluate --policies transfer --buildings building_train_8 --weathers singapore_7 --steps 288 --results-dir results/person1-water-reset-288
```

Hai rollout thực tế chạy song song trên cùng máy. Thời gian dưới đây là tổng thời gian
`tracker.step`, tính từ `288 * seconds_per_step` trong summary; không gồm load môi trường,
khởi tạo policy hay xuất chart. Không dùng để so hiệu năng phần cứng hoặc suy ra thời gian Kaggle.

## Kết quả

| Scenario | Bước | Total reward | Mean reward / bước | Thời gian rollout |
| --- | ---: | ---: | ---: | ---: |
| `building_train_1/fairbanks_1` | 288 | -0.060246202 | -0.000209188 | 33.68 s |
| `building_train_8/singapore_7` | 288 | -0.622645812 | -0.002161965 | 25.88 s |

Các thành phần dưới đây là tổng các trường normalized mà evaluator xuất ra, trước
trọng số `0.6 / 0.2 / 0.2`; productivity regret có dấu âm, energy và carbon là chi phí dương.

| Scenario | Productivity regret | Energy cost | Carbon emission | Occupancy trung bình |
| --- | ---: | ---: | ---: | ---: |
| `building_train_1/fairbanks_1` | 0.000000000 | 0.107794078 | 0.193436927 | 0.000000000 |
| `building_train_8/singapore_7` | -0.303332508 | 1.800741392 | 0.402490096 | 0.006944444 |

Các summary đều có đúng 288 bước và số liệu hữu hạn; log có kết thúc `FINAL RESULTS SUMMARY`.
Fairbanks có occupancy bằng 0 trong đoạn chạy này, Singapore cũng rất ít, nên không thể
kết luận khả năng giữ comfort khi có người sử dụng từ hai smoke test này.

## Kiểm tra hành vi và tiêu chí hoàn thành

`python -m unittest smart_buildings.baselines.transfer_policy_test` đạt 2 test methods,
kiểm tra trên cả hai cấu trúc building:

- Với cùng observation có nhu cầu sưởi khác nhau giữa các AHU, chỉ action nhiệt độ nước tăng;
  mọi continuous action còn lại và toàn bộ discrete action trùng baseline.
- Trong trường hợp không cần sưởi hoặc đã bão hòa, action trùng baseline.
- Giữ đúng tên `transfer`, shape theo metadata, dtype `float32`/`int32`, giá trị hữu hạn,
  continuous action trong `[-1, 1]` và discrete action thuộc `{0, 1}`.

CI đã bổ sung hai test này. Hai training scenario yêu cầu đều chạy đủ 288 bước.

## Kết quả chi tiết và bước tiếp theo

Log, summary, chart và CSV được lưu cục bộ ở:

- `results/person1-water-reset-288/cold.log`
- `results/person1-water-reset-288/hot.log`
- `results/person1-water-reset-288/building_train_1/fairbanks_1/transfer/`
- `results/person1-water-reset-288/building_train_8/singapore_7/transfer/`

`results/` được Git bỏ qua; báo cáo này giữ số liệu nhỏ để review. Người khác cần chạy
lại bằng lệnh trên hoặc nhận artifact qua kho riêng của nhóm.

Đã đạt tiêu chí chạy được của người 1. Chưa chạy baseline tham chiếu 8640 bước, chưa
so sánh full-episode và chưa nộp Kaggle. Người 2 cần so `transfer` với `pid_water` ở cùng
horizon 8640 bước và cùng scenario trước khi chọn biến thể làm policy chính.
