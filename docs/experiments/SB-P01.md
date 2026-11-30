# SB-P01 · Baseline `pid_water` tại entry point `transfer`

| Mục | Giá trị |
| --- | --- |
| Trạng thái mã | `DONE` |
| Người thực hiện | Codex, vai trò policy của thành viên 1 |
| Ngày nghiệm thu | 30/11/2026, 13:21 giờ Việt Nam |
| Round nghiệm thu | `r03` |
| Git HEAD trước khi chạy | `5c170d5de0cea188971eea09e94b2bb4c5efbcdc` trên `work/ngay-1` |
| Candidate | `TransferPolicy`, mặc định và `preset="baseline"`. SHA-256 của tệp policy tại lúc chạy là `11b54108adcc4024cd5ddbc7d4173405aeeb04be9d41ed07cf3d6b7f41111684`. |
| Đích điểm Kaggle | `UNVERIFIED` |

## Nguồn và quyết định

- Dùng `PIDWaterResetPolicy` và `PIDPolicy` từ snapshot starter kit `1fb75606d12e016463fbc63de704967c5b2bf9d5`. `git diff` xác nhận hai tệp baseline khớp snapshot này. Phần triển khai của nhóm là lớp kế thừa để đăng ký preset và đặt lại trạng thái, cùng kiểm thử và nội dung trợ giúp CLI. [Starter kit chính thức](https://github.com/smart-buildings-2026/starter-kit/tree/1fb75606d12e016463fbc63de704967c5b2bf9d5) · [pid_plus.py](../../smart_buildings/baselines/pid_plus.py) · [pid.py](../../smart_buildings/baselines/pid.py) · [LICENSE](../../LICENSE) · [NOTICE](../../NOTICE)
- Giữ ngưỡng reset nước `RESET_FULL_K = 4.0` K, trọng số effort `1.0`, quantile `0.25`, deadband `0.25` K, gain tích phân nước `0.0` và hệ số suy giảm `0.99`. Ngưỡng reheat và damper đều là `2.0` K. PID dùng `kp = 0.5`, `ki = 0.02`, `kd = 0.1` và giới hạn tích phân `10.0`. Controller đọc lịch từ metadata và dùng sai số theo nhiệt độ trung bình của các vùng thuộc mỗi AHU. Biến thể `2.0` K ở `071b52e` là tham khảo.
- Constructor chọn `baseline` khi bỏ qua preset hoặc truyền `None`. Preset sai sinh `ValueError` có tên preset hợp lệ. Reset dùng lại logic PID và xóa tích phân nước cùng effort lưu từ bước trước. Evaluator tiếp tục dùng khóa `transfer` và tạo policy mới cho mỗi episode. [TransferPolicy](../../smart_buildings/baselines/transfer_policy.py) · [Evaluator](../../smart_buildings/evaluate.py)
- Hai kịch bản lấy từ tập `smoke` của manifest `shipped-v1` với config và dữ liệu đi kèm HEAD, 2 bước mỗi policy cho mỗi kịch bản. Hai policy dùng cùng điều kiện khởi tạo của evaluator. Lượt audit sẵn có ghi revision `238315293f38793da8105c5f8b5ef31600c6bcce`; lượt `r03` tạo lại bằng chứng từ mã đang bàn giao. [Manifest](../trien-khai/scenarios-v1.json) · [Bằng chứng phiên bản](../../results/sb/r03-policy-base/verification.json)

## Lệnh và môi trường

Chạy từ gốc repo trên Windows 64-bit build 26300, CPU Intel x64 với 12 luồng logic. Dùng `.venv` có sẵn với Python 3.12.16. Tất cả dependency runtime khớp pin trong `pyproject.toml`, gồm NumPy 2.0.2, Numba 0.60.0, pandas 2.3.3, gin-config 0.5.0 và matplotlib 3.10.0. `uv pip check` đạt với 82 gói. `uv lock --check --offline` báo chênh extra `learned` đã được ghi trong hướng dẫn môi trường. [Pin runtime](../../pyproject.toml) · [Hướng dẫn môi trường](../trien-khai/PHUONG-PHAP-DANH-GIA.md#moi-truong)

```powershell
$py = '.\.venv\Scripts\python.exe'
$env:MPLBACKEND = 'Agg'
& $py -m unittest -v smart_buildings.baselines.transfer_policy_test
& $py -m smart_buildings.smart_control.simulator.return_air_mixing_test
& $py -m smart_buildings.evaluate --policies pid_water transfer --buildings building_train_1 --weathers fairbanks_1 --steps 2 --results-dir results/sb/r03-policy-base
& $py -m smart_buildings.evaluate --policies pid_water transfer --buildings building_train_8 --weathers phoenix_4 --steps 2 --results-dir results/sb/r03-policy-base
& $py -m compileall -q smart_buildings check_scales.py score_leaderboard.py
```

## Đối chiếu nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
| --- | --- | --- |
| CLI gốc nhận `transfer`. Constructor mặc định và preset `baseline` cho cùng action và state khi khởi tạo lại. | Đạt. Cả hai constructor khớp với instance mới sau reset trên hai layout. Kiểm thử cũng xác nhận khóa đăng ký và thông báo khi preset sai. | [Kiểm thử](../../smart_buildings/baselines/transfer_policy_test.py) · [Log kiểm thử](../../results/sb/r03-policy-base/transfer-policy-test.log) |
| Action khớp từng phần tử với `pid_water` trên hai layout. Cả hai lượt CLI đủ bước. | Đạt. Mỗi layout có 5 observation cùng đầu vào qua sưởi, trong dải và làm lạnh, sau đó phát lại observation đầu sau reset. Mọi action đều hữu hạn, đúng shape, dtype và miền giá trị. Cả 4 rollout đủ 2 bước. | [Log Fairbanks](../../results/sb/r03-policy-base/cli-fairbanks_1.log) · [Log Phoenix](../../results/sb/r03-policy-base/cli-phoenix_4.log) · [Đối chiếu rollout](../../results/sb/r03-policy-base/verification.json) |
| `transfer_policy_test` đạt, có nguồn, tham số, lệnh tái lập và bốn summary. | Đạt. 3 kiểm thử policy, 4 kiểm thử hồi quy return-air mixing và kiểm tra biên dịch đều đạt. | [Log policy](../../results/sb/r03-policy-base/transfer-policy-test.log) · [Log hồi quy simulator](../../results/sb/r03-policy-base/return-air-mixing-test.log) · Bảng summary bên dưới |

## Kết quả smoke

| Kịch bản | Shape liên tục, rời rạc | Bước mỗi policy | Tổng reward mỗi policy | Summary |
| --- | --- | ---: | ---: | --- |
| `building_train_1/fairbanks_1` | `(92,)`, `(5,)` | 2 | 0.0 | [pid_water](../../results/sb/r03-policy-base/building_train_1/fairbanks_1/pid_water/summary.json) · [transfer](../../results/sb/r03-policy-base/building_train_1/fairbanks_1/transfer/summary.json) |
| `building_train_8/phoenix_4` | `(71,)`, `(4,)` | 2 | 0.0 | [pid_water](../../results/sb/r03-policy-base/building_train_8/phoenix_4/pid_water/summary.json) · [transfer](../../results/sb/r03-policy-base/building_train_8/phoenix_4/transfer/summary.json) |

Mỗi cặp có cùng các giá trị mô phỏng trong summary. Ba tệp `timeseries.csv`, `reward_components.csv` và `ahu_log.csv` khớp theo byte trong từng cặp. Các lượt chạy đều có occupancy trung bình bằng 0 và chỉ xác nhận tích hợp CLI. So sánh action lấy từ kiểm thử, còn mốc `0.00950` cần kết quả Kaggle đã chấm. [Bằng chứng rollout và SHA-256](../../results/sb/r03-policy-base/verification.json)

Round `r01` và `r02` là lượt kiểm tra trước khi hoàn tất phần trợ giúp CLI. Round `r03` dùng phiên bản bàn giao để làm bằng chứng nghiệm thu.

## Tiếp tục

SB-P02 có thể dùng preset này làm đối chứng. SB-E02 và SB-K02 có thể dùng entry point `transfer` sau khi đủ các phụ thuộc riêng của từng mã.
