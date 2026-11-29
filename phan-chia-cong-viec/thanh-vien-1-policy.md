# Thành viên 1 — Policy

Dùng [PowerShell dùng chung](README.md#powershell) và [mẫu ghi thí nghiệm](../docs/EXPERIMENT_TEMPLATE.md). Giữ `pid_water` làm mốc cố định trong đợt này.

<a name="viec-01"></a>

## Công việc 01 — Tái lập baseline pid_water

**Trạng thái** · Chưa bắt đầu.

Thành viên 1 phụ trách. Có thể bắt đầu với môi trường Python 3.12 và hai cấu hình đã có trong repo. Đọc lớp `PIDWaterResetPolicy`, các pin runtime và số liệu tham chiếu. [pid_plus.py](../smart_buildings/baselines/pid_plus.py) · [pyproject.toml](../pyproject.toml) · [baseline_returns.json](../baseline_returns.json).

Tạo `docs/experiments/01-pid-water.md` từ mẫu. Giữ log và số liệu chi tiết tại `results/hvac-round-01/01-baseline/smoke/` và `results/hvac-round-01/01-baseline/full/`. Dùng cùng một commit simulator cho cả hai horizon.

### Lệnh PowerShell

```powershell
git rev-parse HEAD
git status --short -- smart_buildings pyproject.toml score_leaderboard.py baseline_returns.json
git ls-tree HEAD -- smart_buildings/smart_control smart_buildings/training_scenarios smart_buildings/weather smart_buildings/evaluate.py smart_buildings/baselines/pid.py smart_buildings/baselines/pid_plus.py
Get-FileHash -Algorithm SHA256 pyproject.toml,baseline_returns.json
$reference = Get-Content -Raw -Encoding UTF8 baseline_returns.json | ConvertFrom-Json
$referenceLoss = @($reference.PSObject.Properties | ForEach-Object {
    [pscustomobject]@{
        scenario = $_.Name
        loss = [math]::Abs([double]$_.Value.pid_water / 8640)
    }
})
$referenceLoss | Measure-Object -Property loss -Average
$referenceLoss | Sort-Object loss -Descending | Select-Object -First 2

$run = 'results/hvac-round-01/01-baseline'
Invoke-HvacEpisode -RunDir "$run/smoke" -Building building_train_1 -Weather fairbanks_1 -Steps 288 -Policies pid_water
Invoke-HvacEpisode -RunDir "$run/smoke" -Building building_train_8 -Weather phoenix_4 -Steps 288 -Policies pid_water
Invoke-HvacEpisode -RunDir "$run/full" -Building building_train_1 -Weather fairbanks_1 -Steps 8640 -Policies pid_water
Invoke-HvacEpisode -RunDir "$run/full" -Building building_train_8 -Weather phoenix_4 -Steps 8640 -Policies pid_water
```

### Nghiệm thu và bàn giao

- Xác nhận 30 dòng tham chiếu cho `pid_water`, ghi điểm **Local tham chiếu** và hai cặp xấu nhất. Ghi hai smoke test 288 bước trong phần kiểm tra khả năng chạy.
- Có hai `summary.json` đủ 8.640 bước ở `full/<building>/<weather>/pid_water/` và `wall-times.csv`. Ghi total reward, loss từng cặp, comfort regret, chi phí năng lượng, carbon chuẩn hóa và thời gian. Đối chiếu return từng cặp với JSON đi kèm repo. Nếu lệch, kiểm tra checkout, phiên bản phụ thuộc và cách lấy reward của evaluator, ghi chênh lệch cùng nguyên nhân đã xác minh hoặc còn đang điều tra.
- Giao `docs/experiments/01-pid-water.md`, SHA simulator và vị trí hai run cho `04`. Dùng run baseline mới ghép với ứng viên ở `04` để hai policy có cùng điều kiện đo.

<a name="viec-03"></a>

## Công việc 03 — Triển khai ứng viên water-reset và kiểm tra action

**Trạng thái** · Chưa bắt đầu. Có báo cáo smoke của nhánh cũ.

Thành viên 1 phụ trách. Bắt đầu khi import được `pid_water` và load được hai cấu hình dưới đây. Đọc báo cáo smoke trên `feat/water-reset-policy` và xem thay đổi so với mã baseline. Giả thuyết là tăng độ dốc đáp ứng nhiệt nước cấp giúp vùng thiếu nhiệt hồi phục sớm hơn. Lượt đầu chỉ thử `RESET_FULL_K = 2.0` thay cho `4.0`. Thành phần bão hòa phía gió vẫn có thể chi phối nhiệt độ nước. [Giao diện TransferPolicy](../smart_buildings/baselines/transfer_policy.py) · [Giao thức của thành viên 2](thanh-vien-2-danh-gia.md#viec-02).

- Sửa `smart_buildings/baselines/transfer_policy.py` và `smart_buildings/baselines/transfer_policy_test.py`. Dùng lớp kế thừa `PIDWaterResetPolicy` dưới key `transfer` đã có trong `POLICY_MAP`. Dùng metadata và chỉ mục action theo cấu hình. Tái sử dụng bước CI chạy unit test trong `.github/workflows/ci.yml` khi áp dụng commit của nhánh.
- Ưu tiên commit `ae6ec8d422c384bfa8fa2c0bedb5814f661acb36`. Nếu thiếu ref, kiểm tra nhánh remote và lấy ref khi có quyền. Nếu nhánh và commit đều vắng, triển khai lớp con với hằng số trên và thuộc tính `name` trả `"transfer"`, rồi viết kiểm tra tương đương theo tiêu chí bên dưới.
- Tạo `docs/experiments/03-water-reset.md`. Lưu unit test log, smoke log và summary ghép cặp tại `results/hvac-round-01/03-smoke/`.

### Lệnh PowerShell

```powershell
git status --short
git branch -a --list '*water-reset-policy*'
git cat-file -e 'ae6ec8d422c384bfa8fa2c0bedb5814f661acb36^{commit}'
if ($LASTEXITCODE -eq 0) { git show --stat ae6ec8d422c384bfa8fa2c0bedb5814f661acb36 }
git cat-file -e '071b52eed2335201dfb2ef1f3052ade6a3322f7e:docs/experiments/2026-11-28-water-reset-policy.md'
if ($LASTEXITCODE -eq 0) {
    git show '071b52eed2335201dfb2ef1f3052ade6a3322f7e:docs/experiments/2026-11-28-water-reset-policy.md'
}
```

Nếu thay đổi chưa có trong cây làm việc, dùng `git cherry-pick -x ae6ec8d422c384bfa8fa2c0bedb5814f661acb36` trên nhánh công việc sạch hoặc áp dụng phần thay đổi cần thiết khi base đã dịch chuyển. Đọc diff và xử lý xung đột trước khi đo.

```powershell
$smoke = 'results/hvac-round-01/03-smoke'
New-Item -ItemType Directory -Force -Path $smoke | Out-Null
& $RepoPython -m unittest -v smart_buildings.baselines.transfer_policy_test 2>&1 |
    Tee-Object -FilePath "$smoke/action-contract.log"
if ($LASTEXITCODE -ne 0) { throw 'Kiểm tra action thất bại.' }

Invoke-HvacEpisode -RunDir $smoke -Building building_train_1 -Weather fairbanks_1 -Steps 288 -Policies pid_water,transfer
Invoke-HvacEpisode -RunDir $smoke -Building building_train_8 -Weather singapore_7 -Steps 288 -Policies pid_water,transfer
git diff --check
```

### Nghiệm thu và bàn giao

- Unit test trên hai cấu hình có topology khác nhau kiểm tra trực tiếp giá trị `get_action` trước bước ép kiểu của evaluator. `continuous_action` có shape `(3K+2+2V,)`, dtype `float32`, hữu hạn và thuộc `[-1, 1]`. `discrete_action` có shape `(K+1,)`, dtype `int32` và chỉ có `0` hoặc `1`. `K` là số AHU và `V` là số VAV. Đối chiếu cả hai shape với `action_spec`.
- Với observation gây nhu cầu sưởi khác nhau giữa các AHU, chỉ nhiệt độ nước cấp tăng so với baseline ở vùng đáp ứng. Khi không cần sưởi hoặc đã bão hòa, action bằng baseline. Kiểm tra diff để xác nhận rule dùng trạng thái và metadata thay cho danh tính tòa nhà hay nhãn weather.
- Cả bốn summary smoke có `total_steps=288` và số liệu hữu hạn. Ghi chính xác commit, cấu hình, lệnh, kết quả test và artifact. Đưa ra dự đoán kiểm được ở full episode, ví dụ comfort cải thiện ở cặp lạnh nhưng có thể tăng chi phí hoặc carbon khi nhiệt nước tăng.
- Giao `docs/experiments/03-water-reset.md` và SHA hoặc patch xác định chính xác mã ứng viên cho `04`. Kết luận chọn policy dựa trên kết quả full episode ở `05`.
