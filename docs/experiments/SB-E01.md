# SB-E01 · Kiểm tra môi trường và khóa đầu vào đánh giá

| Mục | Giá trị |
| --- | --- |
| Trạng thái mã | `DONE` |
| Người thực hiện | Codex, vai trò đánh giá của thành viên 2 |
| Ngày nghiệm thu | 30/11/2026, 13:30 giờ Việt Nam |
| Round | `r01` |
| Git HEAD đầu vào | `3bd5bd672745d72f6c91858e0eae9d2be5b628df` trên `work/ngay-1` |
| Đối chứng | `PIDWaterResetPolicy` qua khóa CLI `pid_water` |
| Đích điểm Kaggle | `UNVERIFIED` |

## Nguồn và phiên bản

- Dùng snapshot starter kit `1fb75606d12e016463fbc63de704967c5b2bf9d5` có trong lịch sử repo. `git diff` xác nhận simulator, hai tệp PID, bộ kịch bản, dữ liệu thời tiết, `training_set.yaml`, `baseline_returns.json`, `LICENSE` và `NOTICE` khớp snapshot này. Lệnh rollout dùng evaluator của nhóm tại HEAD, nơi SB-P01 đã cập nhật phần trợ giúp CLI. Git tree của `smart_buildings/smart_control` là `bcb7e1f547bdedf50e2b05573fb83f30489996d2`. [Snapshot chính thức](https://github.com/smart-buildings-2026/starter-kit/tree/1fb75606d12e016463fbc63de704967c5b2bf9d5) · [Evaluator](../../smart_buildings/evaluate.py) · [LICENSE](../../LICENSE) · [NOTICE](../../NOTICE)
- Manifest `shipped-v1` có SHA-256 checkout Windows (CRLF) `c0d4761a0a1b75fa5473ce534af3fc98a56a8b6434ba1c841d49e0af1930edee`. SHA-256 blob tại Git HEAD (LF) là `ec23e3551abfe3c1926a6b3f0a5c6d5214b9e231b9a96e2c5e7bcb2669e47bdc`. Đã đối chiếu nội dung sau khi chuẩn hóa xuống dòng. Bảng kiểm tra lưu đường dẫn và SHA-256 của từng input, gồm cả CSV thời tiết Gin tham chiếu. [Manifest](../trien-khai/scenarios-v1.json) · [Bằng chứng đầu vào](../../results/sb/r01-starter-smoke/verification.json)

## Môi trường

Dùng lại `.venv` có cài editable với CPython 3.12.16 trên Windows 11 x64 build 26300, CPU Intel x64 có 12 luồng logic. Cả 22 gói runtime khớp pin trong `pyproject.toml`, gồm NumPy 2.0.2, Numba 0.60.0, Gymnasium 1.2.0, Gin 0.5.0, pandas 2.3.3 và PyYAML 6.0.3. Bốn lệnh chính chạy tuần tự, mỗi lệnh dùng một tiến trình. Numba báo cấu hình mặc định 12 luồng. Matplotlib dùng backend `Agg`. [Phiên bản gói và CPU](../../results/sb/r01-starter-smoke/verification.json) · [Pin runtime](../../pyproject.toml) · [CI](../../.github/workflows/ci.yml)

`uv` trên PATH bị từ chối thực thi và cache mặc định của `uv` bị từ chối ghi. Bản `uv` 0.13.10 trong `artifacts/setup/uv/bin/uv.exe` chạy được với `UV_CACHE_DIR` trỏ tới `artifacts/setup/uv-cache`. `uv pip check` xác nhận 82 gói tương thích. `uv lock --check --offline` trả mã 1 vì thiếu extra `learned` trong lockfile. Môi trường runtime hiện có đã qua kiểm tra pin và rollout. Khi cài mới, dùng editable từ `pyproject.toml` theo CI. [Log kiểm tra gói](../../results/sb/r01-starter-smoke/uv-pip-check.log) · [Log lockfile](../../results/sb/r01-starter-smoke/uv-lock-check.log)

## Đối chiếu nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
| --- | --- | --- |
| Simulator import và chạy với dependency đã ghim | Đạt. Python 3.12.16, 22/22 pin khớp, 82 gói tương thích và 2/2 lượt CLI thoát mã 0. | [Kiểm tra môi trường](../../results/sb/r01-starter-smoke/verification.json) · [Kiểm tra gói](../../results/sb/r01-starter-smoke/uv-pip-check.log) |
| 20 cặp `dev`, 10 `holdout`, 5 `screen`, 2 `smoke` và giữ riêng hai tòa nhà | Đạt. Mỗi tập có các cặp duy nhất. `dev ∪ holdout` khớp đúng 30 cặp trong `training_set.yaml`. `screen` và `smoke` nằm trong `dev`. Hai tập chính rời nhau theo tòa nhà, với `building_train_2` và `building_train_7` thuộc `holdout`. Đã parse Gin và YAML, đọc hai mảng NPY cho cả 30 cặp. | [Kết quả kiểm tra 120 tệp](../../results/sb/r01-starter-smoke/verification.json) |
| Hai smoke, hai regression, điểm tham chiếu và lệnh tái lập | Đạt. Cả hai smoke ghi đủ hai bước hữu hạn. Return-air mixing đạt 4/4, boiler energy balance đạt 5/5. Điểm tham chiếu tính lại là `0.05414`. | [Return-air mixing](../../results/sb/r01-starter-smoke/return-air-mixing-test.log) · [Boiler energy balance](../../results/sb/r01-starter-smoke/boiler-energy-balance-test.log) · [Kiểm tra kết quả](../../results/sb/r01-starter-smoke/verification.json) |

### Kết quả smoke và điểm tham chiếu

| Kịch bản | Action liên tục, rời rạc | Bước | Tổng reward | Giây/bước | Giây toàn lệnh | Đầu ra |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `building_train_1/fairbanks_1` | `(92,)`, `(5,)` | 2 | 0.0 | 0.492 | 8.575 | [Summary](../../results/sb/r01-starter-smoke/building_train_1/fairbanks_1/pid_water/summary.json) · [Log](../../results/sb/r01-starter-smoke/cli-fairbanks_1.log) |
| `building_train_8/phoenix_4` | `(71,)`, `(4,)` | 2 | 0.0 | 0.245 | 6.408 | [Summary](../../results/sb/r01-starter-smoke/building_train_8/phoenix_4/pid_water/summary.json) · [Log](../../results/sb/r01-starter-smoke/cli-phoenix_4.log) |

`seconds_per_step` đo trong evaluator. Thời gian toàn lệnh gồm khởi tạo, mô phỏng và lưu báo cáo. Cả hai ca smoke có occupancy trung bình bằng 0 và xác nhận đường chạy tích hợp. Điểm local `pid_water` là `0.05414129648076271`, lấy trung bình `abs(total_reward / 8640)` của đúng 30 cặp đã lưu. [Dữ liệu tham chiếu](../../baseline_returns.json) · [Phép tính và kết quả](../../results/sb/r01-starter-smoke/verification.json)

Kiểm tra chéo SB-P01 trên HEAD hiện tại đạt 3/3 kiểm thử policy. SHA-256 của `transfer_policy.py` khớp hồ sơ SB-P01. Ở mỗi ca smoke, `reward_components.csv` khớp theo byte với cả `pid_water` và `transfer` của lượt SB-P01 `r03`. [SB-P01](SB-P01.md) · [Log kiểm tra chéo](../../results/sb/r01-starter-smoke/sb-p01-transfer-policy-test.log)

## Tái lập trên máy thứ hai

Dùng checkout tại revision đầu vào ở trên và chạy từ gốc repo. Với máy Windows chưa có môi trường phù hợp, tạo venv bằng các lệnh dưới đây. Trên Linux, dùng `python3.12 -m venv .venv` và đổi đường dẫn Python thành `.venv/bin/python`.

```powershell
py -3.12 -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -e .
& $py -m pip check
```

Với venv tạo bằng uv, dùng `uv pip check --python $py`. Trên máy đã kiểm tra, dùng bản binary trong workspace và cache có quyền ghi.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py --version
$uv = '.\artifacts\setup\uv\bin\uv.exe'
$env:UV_CACHE_DIR = Join-Path (Get-Location) 'artifacts/setup/uv-cache'
& $uv pip check --python $py
& $uv lock --check --offline

$run = 'results/sb/r01-starter-smoke'
$env:MPLBACKEND = 'Agg'
$env:MPLCONFIGDIR = Join-Path (Get-Location) "$run/.mpl"
& $py -m smart_buildings.evaluate --policies pid_water --buildings building_train_1 --weathers fairbanks_1 --steps 2 --results-dir $run
& $py -m smart_buildings.evaluate --policies pid_water --buildings building_train_8 --weathers phoenix_4 --steps 2 --results-dir $run
& $py -m smart_buildings.smart_control.simulator.return_air_mixing_test
& $py -m smart_buildings.smart_control.simulator.boiler_energy_balance_test
& $py -m unittest -v smart_buildings.baselines.transfer_policy_test
```

Sao chép [`verify.py`](../../results/sb/r01-starter-smoke/verify.py) từ thư mục kết quả của lượt nghiệm thu vào `$run` trên máy thứ hai. Chạy `& $py "$run/verify.py" $run` để xác nhận pin, manifest, input và hai summary, đồng thời tính lại điểm tham chiếu. `results/` được Git bỏ qua theo quy ước repo, nên một checkout mới cần tạo lại các đầu ra.

## Tiếp tục

SB-E02 có thể dùng manifest `shipped-v1`, snapshot simulator và bằng chứng môi trường ở trên cùng preset `baseline` từ SB-P01. Dùng một worker cho lượt smoke đầu tiên theo phiếu SB-E02. Khi đổi máy hoặc hệ điều hành, đối chiếu một cặp cùng đầu vào trước khi ghép kết quả.
