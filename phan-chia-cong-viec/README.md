# Phân công triển khai HVAC cho nhóm 3 người

Tìm mã trong bảng khi nhận lệnh **“Hoàn thành công việc số N”**. Trạng thái được cập nhật tại đầu việc trong tài liệu của thành viên phụ trách.

| Mã | Đầu việc | Phụ trách | Bắt đầu hoặc bàn giao |
| --- | --- | --- | --- |
| `01` | [Tái lập baseline `pid_water`](thanh-vien-1-policy.md#viec-01) | Thành viên 1 | Bắt đầu ngay. Giao mốc simulator và run baseline cho `04`. |
| `02` | [Khóa tập đánh giá](thanh-vien-2-danh-gia.md#viec-02) | Thành viên 2 | Bắt đầu ngay. Giao danh sách cặp và giao thức cho `04`, `05`. |
| `03` | [Triển khai water-reset và kiểm tra action](thanh-vien-1-policy.md#viec-03) | Thành viên 1 | Bắt đầu ngay với baseline trong mã nguồn. Giao ứng viên đã kiểm tra cho `04`. |
| `04` | [So sánh full episode trên tập chỉnh tham số](thanh-vien-2-danh-gia.md#viec-04) | Thành viên 2 | Cần `01`, `02`, `03`. Giao hai cấu hình đã khóa và kết quả 20 cặp cho `05`. |
| `05` | [Kiểm tra tập giữ lại và chọn policy](thanh-vien-2-danh-gia.md#viec-05) | Thành viên 2 | Cần `04`. Giao kết quả 30 cặp và commit được chọn cho `07`, `08`. |
| `06` | [Xác định template Kaggle và rubric](thanh-vien-3-tich-hop.md#viec-06) | Thành viên 3 | Bắt đầu ngay. Giao giao diện notebook và yêu cầu môn học cho `07`, `08`. |
| `07` | [Tích hợp và kiểm tra Notebook Internet Off](thanh-vien-3-tich-hop.md#viec-07) | Thành viên 3 | Cần `05` và thông tin notebook từ `06`. Giao gói và bản chạy đã kiểm tra cho `08`. |
| `08` | [Viết hướng dẫn tái lập và báo cáo](thanh-vien-3-tich-hop.md#viec-08) | Thành viên 3 | Có thể soạn từ `06`. Chốt với bằng chứng `05`, `07`. |
| `09` | [Đối chiếu điểm Kaggle với mục tiêu](thanh-vien-3-tich-hop.md#viec-09) | Thành viên 3 | Cần `07`, `08` và kết quả Kaggle của đúng bản Notebook. |

Chạy `01`, `02` và `06` song song. `03` có thể chạy cùng `01` khi có cây làm việc và thư mục kết quả riêng. Chỉ mở tập giữ lại sau khi `04` đã khóa mã và tham số. Thành viên 3 có thể soạn báo cáo trong lúc chờ `05`.

## Mục tiêu và nguồn điểm

Tìm policy HVAC đơn giản nhất có bằng chứng đạt **Kaggle ≤ 0.00950**, điểm thấp hơn tốt hơn. Trong repo chưa tìm thấy rubric môn học tính đến 29/11/2026. Dùng **Kaggle Public Leaderboard** làm mốc mặc định cho đến khi rubric chỉ định nguồn khác. Nếu rubric quy định Private Leaderboard hoặc điểm của một submission cụ thể, ghi yêu cầu đó ở việc `06` trước khi kết luận. Xem [Kaggle Overview](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/overview), [Rules](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/rules) và [Leaderboard](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/leaderboard).

- Ghi **Local** cho trung bình đều của `abs(total_reward / 8640)` trên các cặp đang xét. Ghi số cặp và tên tập đi kèm. `score_leaderboard.py` tính điểm này trên kết quả local.
- Ghi **Kaggle Public** hoặc **Kaggle Private** theo trang chấm, kèm ID submission và phiên bản Notebook. Khi chưa có bằng chứng của đúng bản và đúng nguồn, ghi **Chưa xác minh mốc Kaggle**. Chỉ ghi **Đạt** khi có điểm từ nguồn yêu cầu và điểm đó ≤ `0.00950`.
- Nếu có điểm Kaggle cao hơn mốc, ghi khoảng cách `điểm Kaggle − 0.00950`. Nếu chưa có điểm Kaggle, ghi khoảng cách Kaggle **chưa biết**. Có thể ghi riêng khoảng cách local với nhãn **Local**. Lưu phiên bản tốt nhất có bằng chứng ở từng nguồn và phép thử tiếp theo dựa trên kết quả thành phần.

## Điểm xuất phát trong repo

- `main` tại `5ea0a41452793bfe66e770b9c4a658bc3dcde318` chứa `pid_water` và `transfer` mẫu trả action 0. Tính từ 30 episode trong [baseline_returns.json](../baseline_returns.json), `pid_water` có điểm tham chiếu **Local 0.0541412965**. Hai cặp có loss tham chiếu cao nhất là `building_train_1/fairbanks_1` và `building_train_8/phoenix_4`. Việc `01` sẽ đo lại baseline với môi trường đã chốt.
- Nhánh `feat/water-reset-policy` có commit ứng viên `ae6ec8d422c384bfa8fa2c0bedb5814f661acb36` và báo cáo `docs/experiments/2026-11-28-water-reset-policy.md` tại `071b52eed2335201dfb2ef1f3052ade6a3322f7e`. Báo cáo ghi hai smoke test 288 bước, ở `building_train_1/fairbanks_1` và `building_train_8/singapore_7`. Chưa có so sánh full episode ghép cặp của ứng viên.
- Cây làm việc khi lập tài liệu có hai summary 2 bước ở `results/route-00965-smoke/` và hai summary `transfer` 8.640 bước ở `results/target-00950-baseline/`. Các tên thư mục là nhãn run. Snapshot `results/public-leaderboard-2026-11-29T054444Z.json` chỉ ghi bảng công khai, chưa có liên kết đến submission của nhóm. Các tệp này nằm ngoài Git và có thể vắng mặt ở bản clone khác.

Đọc [hướng dẫn repo](../README.md), [quy ước cộng tác](../CONTRIBUTING.md), [mẫu thí nghiệm](../docs/EXPERIMENT_TEMPLATE.md), [giao diện policy](../smart_buildings/baselines/transfer_policy.py), [evaluator](../smart_buildings/evaluate.py) và [scorer local](../score_leaderboard.py).

<a name="powershell"></a>

## PowerShell dùng chung

Chạy các khối lệnh từ gốc repo và trong cùng phiên PowerShell. Dùng Python 3.12. Nếu chưa có `.venv`, tạo bằng các lệnh dưới đây. `uv.lock` tại mốc trên thiếu `importlib_resources` trong danh sách phụ thuộc trực tiếp của project. Quy trình này dùng các pin trong `pyproject.toml`, theo cách cài runtime của CI. Giữ môi trường đã đúng pin nếu có sẵn.

```powershell
if (-not (Test-Path -LiteralPath '.\.venv\Scripts\python.exe')) {
    py -3.12 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Cần Python 3.12 để tạo môi trường.' }
    & .\.venv\Scripts\python.exe -m pip install -e .
    if ($LASTEXITCODE -ne 0) { throw 'Cài runtime theo pyproject.toml thất bại.' }
}
$RepoPython = (Resolve-Path -LiteralPath '.\.venv\Scripts\python.exe').Path
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding
$env:MPLBACKEND = 'Agg'
$env:PYTHONUTF8 = '1'
@'
import sys
import tomllib
from importlib.metadata import version
from pathlib import Path

assert sys.version_info[:2] == (3, 12), sys.version
print(sys.version)
project = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
for dependency in project["project"]["dependencies"]:
    name, expected = dependency.split("==")
    installed = version(name)
    assert installed == expected, (name, expected, installed)
    print(f"{name}=={installed}")
'@ | & $RepoPython -
if ($LASTEXITCODE -ne 0) { throw 'Phiên bản runtime không khớp.' }
```

Dùng hàm sau để đánh giá đúng một cặp có sẵn, giữ log và thời gian thực của từng lệnh. Dùng thư mục mới khi đổi code, dependency, tham số hoặc số bước. Khi tiếp tục cùng một run, đối chiếu thông tin phiên bản trong hồ sơ trước khi dùng lại summary. Dùng `-Rerun` cho đúng cặp và policy có kết quả hỏng sau khi kiểm tra log.

```powershell
function Invoke-HvacEpisode {
    param(
        [string]$RunDir,
        [string]$Building,
        [string]$Weather,
        [int]$Steps,
        [string[]]$Policies,
        [switch]$Rerun
    )
    $pending = @(
        foreach ($policy in $Policies) {
            $policyDir = Join-Path $RunDir "$Building/$Weather/$policy"
            $summaryPath = Join-Path $policyDir 'summary.json'
            $componentsPath = Join-Path $policyDir 'reward_components.csv'
            $summary = $null
            if (-not $Rerun -and (Test-Path -LiteralPath $summaryPath)) {
                try {
                    $summary = Get-Content -Raw -Encoding UTF8 -LiteralPath $summaryPath |
                        ConvertFrom-Json -ErrorAction Stop
                } catch {
                    Write-Warning "Kiểm tra lại summary lỗi ở $summaryPath"
                }
            }
            if ($null -eq $summary -or $summary.policy -ne $policy -or $summary.total_steps -ne $Steps -or
                $null -eq $summary.seconds_per_step -or
                -not (Test-Path -LiteralPath $componentsPath)) {
                $policy
            }
        }
    )
    if ($pending.Count -eq 0) { return }
    New-Item -ItemType Directory -Force -Path $RunDir | Out-Null
    $started = Get-Date
    $stamp = $started.ToString('yyyyMMdd-HHmmssfff')
    $watch = [Diagnostics.Stopwatch]::StartNew()
    & $RepoPython -m smart_buildings.evaluate --policies @pending --buildings $Building --weathers $Weather --steps $Steps --results-dir $RunDir 2>&1 |
        Tee-Object -FilePath (Join-Path $RunDir "$Building-$Weather-$stamp.log")
    $exitCode = $LASTEXITCODE
    $watch.Stop()
    [pscustomobject]@{
        building = $Building
        weather = $Weather
        policies = $pending -join ','
        steps = $Steps
        started = $started.ToString('o')
        wall_seconds = $watch.Elapsed.TotalSeconds
        exit_code = $exitCode
    } | Export-Csv -NoTypeInformation -Encoding UTF8 -Append -Path (Join-Path $RunDir 'wall-times.csv')
    if ($exitCode -ne 0) { throw "Rollout lỗi ở $Building/$Weather. Xem log $stamp trong $RunDir." }
}
```

## Ghi bằng chứng và tiếp tục

- Cập nhật dòng **Trạng thái** của đầu việc thành **Đang làm**, **Bị chặn** hoặc **Hoàn thành**. Dẫn tới hồ sơ giao việc, ghi thời điểm, người chạy, tiêu chí đã kiểm, phần còn thiếu và cách tiếp tục. Giữ trạng thái **Hoàn thành** cho đầu việc có đầu ra và đủ bằng chứng nghiệm thu.
- Hồ sơ trong `docs/` lưu lệnh thực tế, SHA đầy đủ, phiên bản Python và bộ gói đã cài, tham số, seed hoặc tính tất định, phần cứng, cặp kịch bản, số bước, số liệu gọn và vị trí artifact. Trước khi tái dùng run, kiểm tra mã policy, mã simulator, evaluator, kịch bản, weather và runtime. Nếu run thất bại hoặc dừng giữa chừng, ghi nguyên nhân và chạy lại phần thiếu với cùng phiên bản.
- Ghi phần việc mỗi người thực hiện, hỗ trợ AI đã dùng và cách kết quả được kiểm tra để thành viên 3 có căn cứ viết báo cáo.
- Lưu log, CSV chi tiết và biểu đồ trong `results/`. Ghi đường dẫn chia sẻ riêng có thể truy cập từ máy khác hoặc lệnh tái lập khi artifact chỉ có cục bộ. Giữ credential ngoài hồ sơ và ngoài Git. Làm việc trên cây riêng nếu cần chuyển commit, giữ các thay đổi của thành viên khác.
