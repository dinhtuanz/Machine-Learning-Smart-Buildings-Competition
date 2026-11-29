# Thành viên 2 — Đánh giá

Dùng [PowerShell dùng chung](README.md#powershell) và lưu hồ sơ theo [mẫu thí nghiệm](../docs/EXPERIMENT_TEMPLATE.md).

<a name="viec-02"></a>

## Công việc 02 — Khóa tập đánh giá và ngân sách

**Trạng thái** · Chưa bắt đầu.

Thành viên 2 phụ trách. Bắt đầu ngay với `training_set.yaml`, những thư mục `config.gin` có sẵn và danh sách cặp trong `baseline_returns.json`. Tạo `docs/evaluation/round-01-scenarios.csv` và `docs/evaluation/02-giao-thuc.md`. Ghi SHA hoặc hash của danh sách cặp, simulator và giao thức trước khi xem kết quả của ứng viên. [Danh sách gốc](../smart_buildings/training_set.yaml).

- **Tập chỉnh tham số** gồm 20 cặp của `building_train_1`, `building_train_2`, `building_train_5` và `building_train_8`. Sàng lọc ban đầu trên 5 cặp đã định dưới đây, mỗi cặp từ một trạm thời tiết khác nhau.
- **Tập giữ lại** gồm cả 10 cặp của `building_train_4` và `building_train_7`. Hai tòa nhà và các weather strip của chúng được giữ lại nguyên vẹn. Mở kết quả sau khi `04` đã khóa mã và tham số. Hai tập đều nằm trong dữ liệu local được phát hành.
- **Ngân sách đợt 1** gồm một ứng viên `RESET_FULL_K=2.0` và baseline `4.0`, cùng một bộ tham số cho mọi điều kiện. Smoke 288 bước dùng để phát hiện lỗi chạy. So sánh chính gồm 10 episode cho 5 cặp sàng lọc, 30 cho 15 cặp chỉnh tham số còn lại và 20 cho 10 cặp giữ lại. Tính cả hai episode tái lập baseline của `01` và bốn episode kiểm tái lập của `05`, kế hoạch có tối đa 66 episode hoàn chỉnh, mỗi episode 8.640 bước. Ghi lượt thử lại do lỗi riêng và ước tính giờ máy từ run `01`.
- Đợt tiếp theo chỉ bắt đầu khi có giả thuyết từ chênh lệch đã đo. Đăng ký trước một thay đổi, ngân sách mới và tập giữ lại chưa dùng để ra quyết định. Có thể dùng cấu hình công khai mới từ generator nếu cần. Ghi những tập đã mở trong đợt trước.

### Lệnh PowerShell

```powershell
@'
import csv
import json
from pathlib import Path

import yaml

root = Path("smart_buildings/training_scenarios")
training_set = Path("smart_buildings/training_set.yaml")
items = yaml.safe_load(training_set.read_text(encoding="utf-8"))["scenarios"]
pairs = {(item["building"], item["weather"]) for item in items}
configs = {(path.parent.parent.name, path.parent.name) for path in root.glob("*/*/config.gin")}
reference = json.loads(Path("baseline_returns.json").read_text(encoding="utf-8"))
assert len(items) == len(pairs) == 30
assert pairs == configs == {tuple(key.split("/")) for key in reference}
assert len({weather for _, weather in pairs}) == 30

holdout = {"building_train_4", "building_train_7"}
screen = {
    ("building_train_1", "fairbanks_1"),
    ("building_train_2", "atlanta_3"),
    ("building_train_2", "denver_8"),
    ("building_train_5", "singapore_4"),
    ("building_train_8", "phoenix_4"),
}
assert screen <= pairs
assert all(building not in holdout for building, _ in screen)
assert len({weather.rsplit("_", 1)[0] for _, weather in screen}) == 5
assert sum(building in holdout for building, _ in pairs) == 10

path = Path("docs/evaluation/round-01-scenarios.csv")
path.parent.mkdir(parents=True, exist_ok=True)
with path.open("w", newline="", encoding="utf-8") as stream:
    writer = csv.writer(stream)
    writer.writerow(["building", "weather", "partition", "screen"])
    for building, weather in sorted(pairs):
        partition = "holdout" if building in holdout else "tuning"
        writer.writerow([building, weather, partition, int((building, weather) in screen)])
print(f"{path}: 30 pairs, 20 tuning, 10 holdout, 5 screen")
'@ | & $RepoPython -
if ($LASTEXITCODE -ne 0) { throw 'Danh sách cặp chưa khớp với repo.' }
Get-FileHash -Algorithm SHA256 docs/evaluation/round-01-scenarios.csv
```

### Nghiệm thu và bàn giao

- CSV có đúng 30 cặp duy nhất khớp danh sách YAML, các cấu hình và khóa trong JSON tham chiếu. Có đúng 20 dòng `tuning`, 10 dòng `holdout` và 5 dòng `screen=1` thuộc `tuning`. Hai tập rời nhau theo building và weather strip.
- `docs/evaluation/02-giao-thuc.md` có hash CSV, ngân sách, nguồn dữ liệu, tiêu chí chọn ở `05` và thời điểm khóa. Giao hai tệp cho `04` và `05` cùng đường dẫn đến run `01` khi đã có.

<a name="tong-hop"></a>

## Tổng hợp kết quả full episode

Chạy khối này một lần trong phiên PowerShell trước khi gọi `Export-HvacComparison` ở `04` hoặc `05`. Hàm kiểm tra cặp theo CSV khóa ở `02`, đòi summary và reward CSV đủ 8.640 bước, rồi xuất bảng ghép theo cặp và policy. Cột `loss` là điểm **Local** của từng cặp. `comfort_loss` đổi dấu từ normalized productivity regret để cả ba thành phần chi phí đều có chiều thấp hơn tốt hơn. Các cột `comfort_loss`, `energy_cost` và `carbon` là giá trị chuẩn hóa trung bình mỗi bước, trước trọng số `0.6/0.2/0.2`. Bảng cũng lưu chi phí điện/gas và carbon theo đơn vị của evaluator.

```powershell
function Export-HvacComparison {
    param(
        [string]$RunDir,
        [ValidateSet('screen', 'tuning', 'holdout', 'all')][string]$Phase,
        [string]$CsvPath
    )
@'
import csv
import json
import math
import sys
from pathlib import Path

run_dir, phase, csv_path = sys.argv[1:]
root = Path(run_dir)
with Path("docs/evaluation/round-01-scenarios.csv").open(encoding="utf-8", newline="") as stream:
    plan = list(csv.DictReader(stream))
policies = ("pid_water", "transfer")
known = {(r["building"], r["weather"], p) for r in plan for p in policies}
selected = [
    (r["building"], r["weather"]) for r in plan
    if phase == "all" or phase == r["partition"] or (phase == "screen" and r["screen"] == "1")
]
expected_count = {"screen": 5, "tuning": 20, "holdout": 10, "all": 30}[phase]
assert len(plan) == 30 and len(known) == 60
assert len(selected) == len(set(selected)) == expected_count
required = {(b, w, p) for b, w in selected for p in policies}
found = {f.parts[-4:-1] for f in root.glob("*/*/*/summary.json")}
if required - found or found - known:
    raise SystemExit(f"Missing: {sorted(required - found)}. Unexpected: {sorted(found - known)}")

rows = []
for building, weather, policy in sorted(required):
    directory = root / building / weather / policy
    summary = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
    steps = summary["total_steps"]
    assert steps == 8640 and summary["policy"] == policy, directory
    with (directory / "reward_components.csv").open(encoding="utf-8", newline="") as stream:
        components = list(csv.DictReader(stream))
    assert len(components) == steps, directory
    row = {
        "building": building, "weather": weather, "policy": policy, "steps": steps,
        "total_reward": summary["total_reward"],
        "loss": abs(summary["total_reward"]) / steps,
        "comfort_loss": -summary["total_normalized_productivity_regret"] / steps,
        "energy_cost": summary["total_normalized_energy_cost"] / steps,
        "carbon": summary["total_normalized_carbon_emission"] / steps,
        "avg_occupancy": summary["avg_occupancy"],
        "electricity_cost_usd": math.fsum(float(r["electricity_energy_cost"]) for r in components),
        "gas_cost_usd": math.fsum(float(r["natural_gas_energy_cost"]) for r in components),
        "carbon_kg": math.fsum(float(r["carbon_emitted"]) for r in components),
        "rollout_seconds": summary["seconds_per_step"] * steps,
    }
    assert all(math.isfinite(value) for value in list(row.values())[3:]), directory
    rows.append(row)

path = Path(csv_path)
path.parent.mkdir(parents=True, exist_ok=True)
with path.open("w", encoding="utf-8", newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

for policy in policies:
    group = [row for row in rows if row["policy"] == policy]
    means = {key: math.fsum(row[key] for row in group) / len(group)
             for key in ("loss", "comfort_loss", "energy_cost", "carbon")}
    worst = max(group, key=lambda row: row["loss"])
    seconds = math.fsum(row["rollout_seconds"] for row in group)
    print(f"Local {phase} | {policy} | n={len(group)} | {means}")
    print(f"  Worst: {worst['building']}/{worst['weather']} ({worst['loss']:.10f})")
    print(f"  Tracker rollout: {seconds:.2f} s")
'@ | & $RepoPython - $RunDir $Phase $CsvPath
    if ($LASTEXITCODE -ne 0) { throw "Kết quả $Phase chưa đầy đủ hoặc sai cấu hình." }
}
```

Dùng `rollout_seconds` cho thời gian `tracker.step`. Ghi thêm tổng thời gian theo đồng hồ từ `wall-times.csv` và nêu rõ điều kiện máy, cách chạy tuần tự hay song song. Khi kiểm tra nguyên nhân chênh lệch, đọc `reward_components.csv`, `ahu_log.csv` và `timeseries.csv` theo timestamp. Có thể so các giờ có người sử dụng với giờ vắng để hiểu comfort và chi phí.

<a name="viec-04"></a>

## Công việc 04 — So sánh full episode trên tập chỉnh tham số

**Trạng thái** · Chưa bắt đầu.

Thành viên 2 phụ trách. Bắt đầu khi có mốc simulator của `01`, CSV khóa từ `02` và ứng viên đã qua nghiệm thu `03`. Dùng một checkout đã xác định SHA, có cả hai policy. Tạo `docs/experiments/04-sang-loc.md` và ghi SHA, hash CSV cùng phiên bản runtime trước lượt đầu. Lưu log, summary và reward CSV ở `results/hvac-round-01/<12-ký-tự-SHA>/full/`.

### Lệnh PowerShell

```powershell
$evalCommit = (git rev-parse HEAD).Trim()
$runtimeChanges = git status --porcelain --untracked-files=all -- smart_buildings pyproject.toml uv.lock score_leaderboard.py baseline_returns.json
if ($runtimeChanges) { throw 'Cần checkout đúng mã và dữ liệu đã ghi SHA.' }
git ls-tree HEAD -- smart_buildings pyproject.toml uv.lock score_leaderboard.py baseline_returns.json
Get-FileHash -Algorithm SHA256 docs/evaluation/round-01-scenarios.csv
$round = "results/hvac-round-01/$($evalCommit.Substring(0,12))"
$full = Join-Path $round 'full'
$plan = Import-Csv docs/evaluation/round-01-scenarios.csv

foreach ($pair in ($plan | Where-Object screen -eq '1')) {
    Invoke-HvacEpisode -RunDir $full -Building $pair.building -Weather $pair.weather -Steps 8640 -Policies pid_water,transfer
}
Export-HvacComparison -RunDir $full -Phase screen -CsvPath "$round/screen.csv"
```

Ghi số liệu năm cặp và thông tin phiên bản vào hồ sơ trước khi mở rộng. Nếu có lỗi chạy, kiểm tra log và chạy lại cặp lỗi với cùng code và môi trường. Chạy 15 cặp còn lại với hai cấu hình đã định.

```powershell
foreach ($pair in ($plan | Where-Object { $_.partition -eq 'tuning' -and $_.screen -eq '0' })) {
    Invoke-HvacEpisode -RunDir $full -Building $pair.building -Weather $pair.weather -Steps 8640 -Policies pid_water,transfer
}
Export-HvacComparison -RunDir $full -Phase tuning -CsvPath "$round/tuning.csv"
```

### Nghiệm thu và bàn giao

- `screen.csv` có 10 dòng và `tuning.csv` có 40 dòng, mỗi cặp đủ hai policy và mỗi episode đủ 8.640 bước. Ghi điểm **Local**, cặp xấu nhất của mỗi policy, comfort, chi phí năng lượng, carbon và hai loại thời gian.
- Phân tích ít nhất cặp lạnh `building_train_1/fairbanks_1` và cặp nóng `building_train_8/phoenix_4`. Nêu chênh lệch và xem thành phần nào chi phối, dùng log và timestamp cụ thể để phân biệt giả thuyết với quan sát. Ghi cả khi thay đổi ít hoặc ngược dự đoán.
- Khóa SHA đánh giá, phiên bản môi trường, tham số hai policy, hash CSV và vị trí `full/` trong `docs/experiments/04-sang-loc.md`. Giao hồ sơ và run 20 cặp cho `05`, kèm đường dẫn artifact hoặc cách tái lập.

<a name="viec-05"></a>

## Công việc 05 — Kiểm tra tập giữ lại và chọn policy

**Trạng thái** · Chưa bắt đầu.

Thành viên 2 phụ trách. Bắt đầu khi `04` có kết quả 20 cặp và đủ thông tin khóa. Dùng cùng mã runtime, policy, input và bộ gói với `04`. Nếu đã commit thêm tài liệu, dùng SHA ghi ở `04` để xác định cây kết quả và kiểm tra các tệp runtime tương đương. Nếu mất artifact, tái lập các cặp thiếu trước khi chốt. Giữ nguyên tham số khi chạy tập giữ lại.

Tạo `docs/experiments/05-chon-policy.md`, `docs/evaluation/round-01-results.csv` và `docs/evaluation/round-01-decision.json`. JSON ghi `policy` được chọn, `evaluation_commit` đầy đủ, `policy_source_commit`, `best_by_local_score`, `local_score`, `baseline_local_score`, `holdout_local_score`, `scenarios`, `steps`, `manifest_sha256`, `full_results_dir` và `results_csv`. Cả hai score của bản chọn đều mang nhãn Local trong báo cáo.

### Lệnh PowerShell

Đặt `$evalCommit` theo SHA đầy đủ và `$manifestHash` theo SHA256 của CSV đã lưu ở `04`. Đối chiếu phiên bản runtime và nạp lại các lệnh dùng chung. Khối dưới dùng lại cây `full/` của `04`, hoàn tất tập giữ lại và kiểm đủ 30 cặp cho cả hai policy.

```powershell
if ($evalCommit -notmatch '^[0-9a-f]{40}$' -or $manifestHash -notmatch '^[0-9a-f]{64}$') {
    throw 'Cần SHA đánh giá và hash danh sách cặp đã khóa ở việc 04.'
}
if ((Get-FileHash -Algorithm SHA256 docs/evaluation/round-01-scenarios.csv).Hash -ne $manifestHash) {
    throw 'Danh sách cặp khác bản đã khóa ở việc 04.'
}
git diff --exit-code $evalCommit -- smart_buildings pyproject.toml uv.lock score_leaderboard.py baseline_returns.json
if ($LASTEXITCODE -ne 0) { throw 'Runtime hoặc dữ liệu khác bản đã khóa ở việc 04.' }
$round = "results/hvac-round-01/$($evalCommit.Substring(0,12))"
$full = Join-Path $round 'full'
$plan = Import-Csv docs/evaluation/round-01-scenarios.csv
foreach ($pair in ($plan | Where-Object partition -eq 'holdout')) {
    Invoke-HvacEpisode -RunDir $full -Building $pair.building -Weather $pair.weather -Steps 8640 -Policies pid_water,transfer
}
Export-HvacComparison -RunDir $full -Phase holdout -CsvPath "$round/holdout.csv"
Export-HvacComparison -RunDir $full -Phase all -CsvPath docs/evaluation/round-01-results.csv

& $RepoPython score_leaderboard.py $full --policy pid_water --expect 30 |
    Tee-Object -FilePath "$round/score-pid_water.log"
if ($LASTEXITCODE -ne 0) { throw 'Scorer local lỗi với pid_water.' }
& $RepoPython score_leaderboard.py $full --policy transfer --expect 30 |
    Tee-Object -FilePath "$round/score-transfer.log"
if ($LASTEXITCODE -ne 0) { throw 'Scorer local lỗi với transfer.' }

$repeat = Join-Path $round 'repeat'
Invoke-HvacEpisode -RunDir $repeat -Building building_train_1 -Weather fairbanks_1 -Steps 8640 -Policies pid_water,transfer
Invoke-HvacEpisode -RunDir $repeat -Building building_train_8 -Weather phoenix_4 -Steps 8640 -Policies pid_water,transfer
```

Scorer in các baseline có sẵn từ `baseline_returns.json`. Dùng bảng ghép cặp từ baseline chạy mới để chọn policy. `--expect 30` chỉ cảnh báo khi số cặp thiếu, nên dùng kết quả kiểm kê của `Export-HvacComparison` làm bằng chứng đủ cặp.

### Nghiệm thu và bàn giao

- CSV cuối có đúng 60 dòng, ứng với 30 cặp × hai policy, mỗi dòng đủ 8.640 bước. Điểm Local từ hai lệnh scorer khớp bảng ở độ chính xác scorer in ra. Ghi đầy đủ mean của cả 30 cặp, mean tập giữ lại, cặp xấu nhất, comfort, chi phí năng lượng, carbon và thời gian. Báo cáo ít nhất một cải thiện hoặc suy giảm lớn và nguyên nhân có số liệu hỗ trợ.
- Bốn episode tại `repeat/` tái lập đúng số bước. So sánh total reward và ba tổng chuẩn hóa với `full/`. Ghi trị tuyệt đối của chênh lệch từng trường, yêu cầu ≤ `1e-8` trong cùng môi trường. Nếu lệch, kiểm tra dữ liệu, runtime và cách khởi tạo trạng thái rồi đo lại.
- Chọn `transfer` khi điểm Local cả 30 cặp và điểm giữ lại đều giảm ít nhất `1e-6`, đồng thời worst loss trên 30 cặp và comfort loss trung bình trên tập giữ lại tăng tối đa `1e-6` so với `pid_water`. Trong các trường hợp còn lại, giữ `pid_water` và ghi rõ điều kiện nào quyết định. Lưu cả policy có điểm Local thấp nhất và policy được chọn theo tiêu chí.
- Giao JSON quyết định, CSV, hồ sơ và SHA cho `07`, `08`. Ghi tình trạng mốc Kaggle theo nguồn bằng chứng. Khi chưa có bằng chứng đạt, nêu phép thử nhỏ tiếp theo. Ví dụ thử `RESET_FULL_K=3.0` nếu `2.0` đổi được comfort nhưng làm tăng chi phí. Nếu vùng lạnh thiếu nhiệt dù nước đã bão hòa, dùng log để xác định nút điều khiển cần thử trước khi thêm độ phức tạp.
