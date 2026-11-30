# SB-P02 · Điều hòa sớm theo lịch

| Mục | Giá trị |
| --- | --- |
| Trạng thái mã | `DONE` |
| Người thực hiện | Codex, vai trò policy của thành viên 1 |
| Ngày nghiệm thu | 30/11/2026, giờ Việt Nam |
| Round | `r02` |
| Git HEAD trước khi chạy | `94f02240255b45585f9af3e410861533720a3157` trên `work/ngay-2` |
| Baseline và candidate | `TransferPolicy(preset="baseline")` và `TransferPolicy(preset="precondition")` |
| Phiên bản chạy | [SHA-256 của policy, fixture và manifest, cùng Git tree của simulator](../../results/sb/r02-policy-precondition/verification.json) |
| Đích điểm Kaggle | `UNVERIFIED` |

## Thay đổi và quyết định

- Đối chiếu [hồ sơ SB-P01](SB-P01.md) với mã đầu vào. `transfer_policy.py` khớp SHA-256 `11b54108adcc4024cd5ddbc7d4173405aeeb04be9d41ed07cf3d6b7f41111684` của round nghiệm thu `r03`. Hai tệp `pid.py` và `pid_plus.py` trước sửa khớp snapshot starter kit `1fb75606d12e016463fbc63de704967c5b2bf9d5`. [Starter kit chính thức](https://github.com/smart-buildings-2026/starter-kit/tree/1fb75606d12e016463fbc63de704967c5b2bf9d5) · [LICENSE](../../LICENSE) · [NOTICE](../../NOTICE)
- Preset `precondition` cache vị trí hai cờ lịch từ metadata. Simulator phát `comfort_mode_now` theo lịch hiện tại và `comfort_mode_soon` theo lịch sau 60 phút. Cặp `(0,0)` chọn eco. Các cặp `(0,1)`, `(1,0)` và `(1,1)` chọn comfort. Khi một cờ vắng mặt hoặc có giá trị ngoài `0` và `1`, controller dùng quy tắc giờ và ngày trong tuần của baseline cho bước đó. Biên bù là `0.0 K`. [TransferPolicy](../../smart_buildings/baselines/transfer_policy.py) · [Environment](../../smart_buildings/smart_control/environment/environment.py)
- Controller chọn dải một lần cho mỗi bước. AHU, damper, van reheat và water reset dùng cùng giới hạn. Lịch chọn dải, còn sai số nhiệt độ quyết định lệnh thiết bị. `baseline` là preset mặc định với dải reset nước `4.0 K`. [PID và water reset](../../smart_buildings/baselines/pid_plus.py)

## Lệnh và môi trường

Chạy từ gốc repo trên Windows 11 build 26300 bằng `.venv` Python 3.12.16. Dùng NumPy 2.0.2, Numba 0.60.0, pandas 2.3.3, gin-config 0.5.0 và matplotlib 3.10.0. `uv pip check` kiểm tra thành công 82 gói. Các kịch bản lấy từ tập `smoke` của manifest `shipped-v1`. [Manifest](../trien-khai/scenarios-v1.json) · [Kiểm tra dependency](../../results/sb/r02-policy-precondition/pip-check.log)

```powershell
$py = '.\.venv\Scripts\python.exe'
$env:MPLBACKEND = 'Agg'
$run = 'results/sb/r02-policy-precondition'
& $py -m unittest -v smart_buildings.baselines.transfer_policy_test
& $py -m unittest -v smart_buildings.smart_control.simulator.return_air_mixing_test smart_buildings.smart_control.simulator.boiler_energy_balance_test
& $py -m smart_buildings.evaluate --policies pid_water transfer --buildings building_train_1 --weathers fairbanks_1 --steps 2 --results-dir $run
& $py -m smart_buildings.evaluate --policies pid_water transfer --buildings building_train_8 --weathers phoenix_4 --steps 2 --results-dir $run
& $py -m compileall -q smart_buildings/baselines
```

Đối chứng độc lập dùng lớp `PIDWaterResetPolicy` tại snapshot starter kit với `pid.py` có sẵn, đã xác nhận khớp cùng revision. Chạy lại kiểm thử baseline với lớp tham chiếu đó.

```powershell
@'
import subprocess
import unittest
from unittest.mock import patch

from smart_buildings.baselines import transfer_policy_test

revision = "1fb75606d12e016463fbc63de704967c5b2bf9d5"
git_path = f"{revision}:smart_buildings/baselines/pid_plus.py"
source = subprocess.check_output(["git", "show", git_path])
namespace = {}
exec(compile(source, git_path, "exec"), namespace)
test = transfer_policy_test.TransferPolicyTest("test_baseline_parity_on_smoke_layouts")
with patch.object(transfer_policy_test, "PIDWaterResetPolicy", namespace["PIDWaterResetPolicy"]):
    result = unittest.TextTestRunner(verbosity=2).run(test)
raise SystemExit(not result.wasSuccessful())
'@ | & $py -
```

## Đối chiếu nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
| --- | --- | --- |
| Gọi được `precondition` theo tên và điều hòa đúng trên cả hai layout. | Đạt. Kiểm thử đủ bốn tổ hợp cờ trên mỗi layout, với nhiệt độ cần sưởi, cần làm lạnh và nằm trong dải comfort. Ca `(0,0)` trong giờ làm việc cũng chọn eco. Action đúng shape, dtype và cận theo spec. | [Fixture](../../smart_buildings/baselines/transfer_policy_test.py) · [Log policy](../../results/sb/r02-policy-precondition/transfer-policy-test.log) |
| Nước, AHU và VAV dùng cùng dải. Có kiểm thử cờ thiếu hoặc sai. | Đạt. Kiểm thử đối chiếu action AHU, damper và reheat với controller tham chiếu, kiểm tra cả giới hạn truyền trực tiếp cho water reset và lệnh nhiệt độ HWS. Cờ bị vắng trong metadata, bị cắt khỏi cuối vector hoặc có giá trị NaN, vô cực, phân số hay ngoài miền đều cho action bằng baseline. | [Fixture](../../smart_buildings/baselines/transfer_policy_test.py) · [Log policy](../../results/sb/r02-policy-precondition/transfer-policy-test.log) |
| Parity SB-P01 và một trace chuyển lịch. | Đạt. 5 kiểm thử policy và 9 kiểm thử simulator đạt. Đối chứng trực tiếp với mã starter kit xác nhận từng phần tử action và trạng thái PID của cả preset mặc định và `baseline` trên hai layout, gồm chuỗi qua sưởi, trong dải, làm lạnh rồi reset. Bốn lượt CLI hoàn tất 2 bước mỗi lượt. Rollout `precondition` hoàn tất 24 bước và đi qua hai lần đổi cờ lịch. | [Action parity độc lập](../../results/sb/r02-policy-precondition/upstream-action-parity.log) · [Regression simulator](../../results/sb/r02-policy-precondition/simulator-test.log) · [Bằng chứng phiên bản và rollout](../../results/sb/r02-policy-precondition/verification.json) |

| Kịch bản smoke | Số bước mỗi policy | Summary |
| --- | ---: | --- |
| `building_train_1/fairbanks_1` | 2 | [pid_water](../../results/sb/r02-policy-precondition/building_train_1/fairbanks_1/pid_water/summary.json) · [transfer](../../results/sb/r02-policy-precondition/building_train_1/fairbanks_1/transfer/summary.json) |
| `building_train_8/phoenix_4` | 2 | [pid_water](../../results/sb/r02-policy-precondition/building_train_8/phoenix_4/pid_water/summary.json) · [transfer](../../results/sb/r02-policy-precondition/building_train_8/phoenix_4/transfer/summary.json) |

Trong từng kịch bản, các chỉ số mô phỏng của hai summary và nội dung ba CSV `timeseries.csv`, `reward_components.csv`, `ahu_log.csv` khớp với nhau và với kết quả SB-P01 round `r03`. [SHA-256 và đối chiếu](../../results/sb/r02-policy-precondition/verification.json)

## Trace chuyển lịch

Fixture dùng `building_train_1/fairbanks_1`, lấy action bằng `preset="precondition"` và gửi vào simulator ở mỗi bước 300 giây. Override thời điểm bắt đầu thành `2023-01-03 04:05` trên đồng hồ mô phỏng để đi qua cả đầu cửa sổ điều hòa sớm lẫn đầu giờ comfort trong 24 bước. Round `r01` bắt đầu lúc 04:55 và quan sát cờ đổi trước khi AHU có nhu cầu. Round `r02` cho vùng nguội lâu hơn trước khi cờ `soon` bật. [Log r01](../../results/sb/r01-policy-precondition/transfer-policy-test.log) · [Log r02](../../results/sb/r02-policy-precondition/transfer-policy-test.log)

| Bước và giờ mô phỏng | `(now, soon)` | Dải (K) | AHU bật | Bơm bật | Nhiệt độ HWS chuẩn hóa | Damper / reheat `VAV_1` chuẩn hóa |
| --- | --- | --- | ---: | ---: | ---: | --- |
| 0 · 04:05 | `(0,0)` | 289–298 | 0/4 | 0 | −1.0000 | −1.0000 / −1.0000 |
| 11 · 05:00 | `(0,1)` | 294–297 | 2/4 | 1 | −0.9722 | −0.7158 / −0.7158 |
| 23 · 06:00 | `(1,1)` | 294–297 | 4/4 | 1 | −0.8860 | −0.2198 / −0.2198 |

## Tiếp tục

SB-P03 có thể dùng `precondition` để kết hợp reset áp quạt. Tác động lên điểm được đo trong SB-E03. Mốc Kaggle `0.00950` còn `UNVERIFIED`.
