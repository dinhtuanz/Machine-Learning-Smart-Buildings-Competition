# Thành viên 3 — Tích hợp và bài nộp

Dùng [PowerShell dùng chung](README.md#powershell) và [quy ước cộng tác](../CONTRIBUTING.md). Thao tác Submit trên Kaggle hoặc gửi bài cho giảng viên cần yêu cầu rõ về hành động đó.

<a name="viec-06"></a>

## Công việc 06 — Xác định template Kaggle và rubric

**Trạng thái** · Chưa bắt đầu.

Thành viên 3 phụ trách. Bắt đầu ngay từ các nguồn chính thức và tài liệu môn học nhóm có quyền đọc. Repo hiện chưa có template Notebook hay rubric. Tìm template do ban tổ chức cung cấp ở trang cuộc thi và lưu bản tải về tại `artifacts/kaggle/official-template.ipynb`. Lưu nguồn, tác giả, phiên bản, ngày kiểm tra và hash trong `docs/submission/06-dau-vao.md`. [Kaggle Code](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/code) · [Kaggle Overview](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/overview).

Trong cùng hồ sơ, ghi chữ ký callback, metadata/action spec, cơ chế khởi tạo và reset, cách chạy thử gateway, schema đầu ra, các input cài sẵn và cách bật chế độ chấm theo template. Kiểm tra Rules về đội, quyền dùng/chia sẻ mã, dữ liệu, số lượt nộp và điều kiện nộp. Overview ghi Notebook phải tắt Internet và thời gian chạy CPU/GPU tối đa 9 giờ. Xác nhận lại điều kiện đang áp dụng trước khi nộp. [Kaggle Rules](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/rules) · [Kaggle Overview](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/overview).

Đối chiếu rubric và hướng dẫn môn học nếu có. Ghi nguồn điểm yêu cầu, hạn, định dạng báo cáo và quy định khai báo AI. Khi rubric vắng mặt hoặc chưa chỉ rõ nguồn điểm, ghi giả định **Public Leaderboard**. Ghi mục nào cần xác nhận và vẫn bàn giao các thông tin đã kiểm được.

### Lệnh PowerShell

```powershell
rg -n -i 'rubric|thang điểm|giảng viên|khai báo AI' --glob '*.md' --glob '!phan-chia-cong-viec/**' --glob '!AGENTS.md'
rg --files -g '*.pdf' -g '*.docx' -g '*.xlsx' -g '*.ipynb'
$template = 'artifacts/kaggle/official-template.ipynb'
if (Test-Path -LiteralPath $template) {
    Get-FileHash -Algorithm SHA256 $template
@'
import json
import sys
from pathlib import Path

notebook = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
for cell in notebook["cells"]:
    if cell["cell_type"] == "code":
        print("".join(cell["source"]))
'@ | & $RepoPython - $template | Select-String -Pattern 'class |def |submission|gateway|serve|predict'
    if ($LASTEXITCODE -ne 0) { throw 'Không đọc được template Notebook.' }
}
```

### Nghiệm thu và bàn giao

- `06-dau-vao.md` có liên kết template chính thức, phiên bản/hash, hợp đồng callback và cách xác nhận gateway chạy đúng. Đã ghi các điều kiện Kaggle liên quan và nguồn kiểm tra. Nếu chưa có quyền lấy template hoặc Rules, ghi mục đang thiếu và lưu phần đã xác minh.
- Có bảng đối chiếu rubric đã tìm được với từng đầu ra. Nếu chưa có rubric, ghi nguồn đã kiểm tra, nguồn điểm mặc định và các mục môn học cần nhóm xác nhận. Giao đầu vào Notebook cho `07` và thông tin báo cáo cho `08`.

<a name="viec-07"></a>

## Công việc 07 — Tích hợp commit và kiểm tra Notebook Internet Off

**Trạng thái** · Chưa bắt đầu.

Thành viên 3 phụ trách. Bắt đầu với `docs/evaluation/round-01-decision.json` và bảng đủ 30 cặp của `05`, cùng hợp đồng template từ `06`. Tích hợp bản được chọn trên nhánh công việc theo quy ước review của repo. Đối chiếu mã policy và simulator với SHA đánh giá sau khi tích hợp. Nếu có thay đổi tác động tới kết quả, đưa thay đổi về `05` để đánh giá trước khi đóng gói.

- Sửa `notebooks/kaggle_submission.ipynb` từ template và ghi lệnh đóng gói, phiên bản nguồn ở `docs/submission/07-notebook-offline.md`. Lưu `artifacts/kaggle/round-01/hvac-policy.zip` từ SHA tích hợp, gồm các module cần thiết cùng `LICENSE` và `NOTICE`.
- Dùng lớp `PIDWaterResetPolicy` khi `policy=pid_water` hoặc `TransferPolicy` khi `policy=transfer`. Cài adapter theo chữ ký template, giữ kiểu và shape action, kiểm tra trạng thái được khởi tạo lại theo ranh giới episode của gateway. Dùng cùng nguồn đã khóa trong Notebook, qua cell mã được nhúng hoặc input Kaggle có phiên bản theo template. Kiểm tra đường dẫn import thực tế và nguồn module để tránh nhầm với bản cài sẵn.
- Dùng các gói có sẵn trong môi trường Kaggle hoặc tài nguyên offline có phiên bản mà Rules cho phép. Lưu mô tả nguồn, phiên bản và hash. Chạy gateway thử bằng lệnh hoặc cell mà template quy định và ghi lệnh thực tế, kết quả và đầu ra.
- Dùng **Save Version** với **Save & Run All** trên Kaggle ở chế độ riêng tư và **Internet Off**. Ghi phiên bản, cấu hình, thời gian, kết quả gateway và vị trí log. Đưa bằng chứng vào `artifacts/kaggle/round-01/` hoặc ghi liên kết riêng tư trong hồ sơ. Nếu thiếu quyền Kaggle, hoàn thành kiểm tra cục bộ và ghi điều kiện để người có quyền chạy tiếp.

### Lệnh PowerShell

Sau khi tích hợp mã nguồn và tạo Notebook, chạy từ checkout sạch của bản cần đóng gói.

```powershell
$decision = Get-Content -Raw -Encoding UTF8 docs/evaluation/round-01-decision.json | ConvertFrom-Json
$integrationCommit = (git rev-parse HEAD).Trim()
$policyFiles = @('smart_buildings/__init__.py', 'smart_buildings/baselines/pid.py', 'smart_buildings/baselines/pid_plus.py')
if ($decision.policy -eq 'transfer') {
    $policyFiles += 'smart_buildings/baselines/transfer_policy.py'
}
git diff --exit-code $decision.evaluation_commit -- @policyFiles smart_buildings/smart_control smart_buildings/training_scenarios smart_buildings/weather smart_buildings/evaluate.py pyproject.toml
if ($LASTEXITCODE -ne 0) { throw 'Mã hoặc input khác bản đã đánh giá.' }
git diff --exit-code $integrationCommit -- @policyFiles
if ($LASTEXITCODE -ne 0) { throw 'Commit đóng gói chưa chứa đúng mã đang kiểm tra.' }

$bundle = 'artifacts/kaggle/round-01'
New-Item -ItemType Directory -Force -Path $bundle | Out-Null
git archive --format=zip "--output=$bundle/hvac-policy.zip" $integrationCommit -- @policyFiles LICENSE NOTICE
if ($LASTEXITCODE -ne 0) { throw 'Đóng gói từ Git thất bại.' }
& $RepoPython -m json.tool notebooks/kaggle_submission.ipynb | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Notebook chưa hợp lệ.' }
& $RepoPython -m smart_buildings.smart_control.simulator.return_air_mixing_test
if ($LASTEXITCODE -ne 0) { throw 'Regression test simulator thất bại.' }
Invoke-HvacEpisode -RunDir results/hvac-round-01/07-integration-smoke -Building building_train_1 -Weather fairbanks_1 -Steps 288 -Policies $decision.policy
Get-FileHash -Algorithm SHA256 "$bundle/hvac-policy.zip",notebooks/kaggle_submission.ipynb
```

### Nghiệm thu và bàn giao

- SHA, key policy và hash mã trong gói trùng lựa chọn của `05`. Có kết quả kiểm tra tích hợp, regression và smoke. Với ít nhất hai cấu hình khác nhau, action qua adapter đúng shape, dtype, biên và khớp action của lớp policy tương ứng trên cùng chuỗi observation.
- Notebook chạy thành công từ phiên Kaggle mới với Internet Off trong giới hạn runtime của cuộc thi. Có version, thiết lập Internet, dependency/input version, log kết thúc, thời gian và bằng chứng đầu ra đúng giao diện. Nếu chỉ kiểm tra được local, ghi rõ phần chạy Kaggle còn thiếu.
- Giao Notebook, SHA gói, các hash, kết quả kiểm tra và hồ sơ `07-notebook-offline.md` cho `08`, `09`.

<a name="viec-08"></a>

## Công việc 08 — Viết hướng dẫn tái lập và báo cáo cho giảng viên

**Trạng thái** · Chưa bắt đầu.

Thành viên 3 phụ trách. Có thể soạn dàn ý với thông tin môn học ở `06`. Dùng kết quả đủ 30 cặp và quyết định từ `05` cùng gói và bằng chứng Notebook từ `07` để hoàn thiện. Sửa `docs/submission/08-tai-lap.md` và `docs/submission/08-bao-cao.md`.

- Hướng dẫn tái lập ghi SHA checkout, cách cài đúng pin Python, lệnh smoke, lệnh và dữ liệu full evaluation, cách kiểm đủ 30 cặp, cách chạy Notebook offline, input/version và vị trí bằng chứng. Hướng dẫn cả cách tiếp tục run bị dừng.
- Báo cáo giải thích giao diện action theo metadata, cơ chế `pid_water`, lý do thử `RESET_FULL_K`, thiết kế tập giữ lại, chi phí thử nghiệm, kết quả ghép cặp với baseline và giới hạn khái quát. Trích dẫn bảng Local, kịch bản xấu nhất, comfort, chi phí năng lượng, carbon và thời gian. Ghi điểm Kaggle kèm đúng nguồn khi có bằng chứng từ `09`. Chuẩn bị phần trình bày ngắn về lý do chọn policy, một trường hợp thất bại và phép thử tiếp theo.
- Đối chiếu từng mục rubric với mục báo cáo hoặc artifact. Nếu chưa có rubric, ghi các mục trên theo cấu trúc tạm và phần cần xác nhận. Ghi tên và đóng góp thực tế của từng thành viên kèm commit/kết quả. Ghi công cụ AI đã dùng, phạm vi hỗ trợ và kiểm tra của con người theo quy định môn học. Ghi tác giả, nguồn, phiên bản và giấy phép cho starter kit, dữ liệu, template và mọi mã ngoài nhóm đã sử dụng. [Starter kit](https://github.com/smart-buildings-2026/starter-kit) · [LICENSE](../LICENSE) · [NOTICE](../NOTICE).

### Lệnh PowerShell

Cài đúng runtime trên một cây làm việc sạch rồi nạp hàm tổng hợp của thành viên 2 để kiểm lại artifact full episode. [Tổng hợp kết quả](thanh-vien-2-danh-gia.md#tong-hop).

```powershell
$decision = Get-Content -Raw -Encoding UTF8 docs/evaluation/round-01-decision.json | ConvertFrom-Json
$table = @(Import-Csv -LiteralPath $decision.results_csv)
if ($table.Count -ne 60 -or @($table | Where-Object steps -ne '8640').Count -gt 0) {
    throw 'Kiểm tra lại bằng chứng full episode của việc 05.'
}
Export-HvacComparison -RunDir $decision.full_results_dir -Phase all -CsvPath results/hvac-round-01/08-repro-comparison.csv
& $RepoPython score_leaderboard.py $decision.full_results_dir --policy $decision.policy --expect 30
if ($LASTEXITCODE -ne 0) { throw 'Chưa tái lập được điểm Local từ artifact.' }
Invoke-HvacEpisode -RunDir results/hvac-round-01/08-repro-smoke -Building building_train_8 -Weather singapore_7 -Steps 288 -Policies $decision.policy
```

### Nghiệm thu và bàn giao

- Hướng dẫn được chạy thử từ môi trường sạch và lệnh smoke tạo đủ 288 bước. Đối chiếu điểm Local với `05` từ cùng 30 cặp. Ghi người kiểm tra, SHA, lệnh và log để cả nhóm lặp lại.
- Báo cáo có bảng rubric hoặc giả định tạm, số liệu với nguồn, lý do chọn policy, đóng góp ba người, trích dẫn và khai báo AI theo thông tin môn học đã có. Ghi tình trạng mốc Kaggle và dữ liệu còn thiếu. Bàn giao hai tài liệu, Notebook/version và các liên kết bằng chứng cho nhóm để duyệt trước khi gửi.

<a name="viec-09"></a>

## Công việc 09 — Đối chiếu điểm Kaggle với mục tiêu

**Trạng thái** · Chưa bắt đầu.

Thành viên 3 phụ trách. Bắt đầu đối chiếu với bản Notebook đã kiểm ở `07`, báo cáo `08` và kết quả Kaggle của một submission khớp. Dùng nguồn theo `06`, mặc định là Public Leaderboard. Nếu cần một lượt nộp mới, chỉ thao tác Submit khi có yêu cầu rõ, tài khoản được phép và đã kiểm tra điều kiện cuộc thi. Có thể đọc kết quả lần nộp sẵn có khi có quyền.

Tạo `docs/submission/09-diem-kaggle.md` và cập nhật phần kết quả trong `08-bao-cao.md`. Lưu ảnh hoặc log chứng minh tại `artifacts/kaggle/round-01/` hoặc ghi liên kết riêng tư. Ghi ID submission, trạng thái chấm, loại leaderboard, điểm hiển thị, thời điểm, Notebook URL/version, SHA gói và người nộp. Đối chiếu lịch sử Submissions của đúng đội khi thiếu liên kết giữa hàng trên bảng công khai và phiên bản Notebook. [Kaggle Leaderboard](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/leaderboard).

### Lệnh PowerShell

Các lệnh kiểm tra danh tính gói và đọc lịch sử nếu CLI đã được cài và xác thực. Có thể dùng trang Submissions của cuộc thi để đọc các trường tương ứng. [Tài liệu Kaggle CLI](https://github.com/Kaggle/kaggle-cli/blob/main/docs/competitions.md#kaggle-competitions-submissions).

```powershell
Get-FileHash -Algorithm SHA256 notebooks/kaggle_submission.ipynb,artifacts/kaggle/round-01/hvac-policy.zip
if (Get-Command kaggle -ErrorAction SilentlyContinue) {
    kaggle competitions submissions -c neurips-2026-smart-buildings
}
```

### Nghiệm thu và bàn giao

- Có bằng chứng Kaggle của bản khớp và nguồn điểm do rubric yêu cầu, hoặc ghi **Bị chặn** với nguyên nhân cụ thể và phần hồ sơ đã chuẩn bị. Giữ điểm Local trong cột riêng. Chỉ ghi mốc **Đạt** khi điểm Kaggle đã xác minh ≤ `0.00950`.
- Nếu điểm cao hơn mốc, ghi khoảng cách, submission và phiên bản có điểm xác minh tốt nhất theo nguồn yêu cầu, đồng thời liên kết lựa chọn tốt nhất theo Local. Dùng kết quả thành phần ở `05` để đề xuất đúng một phép thử tiếp theo có giả thuyết và tiêu chí đo. Nếu chưa có điểm Kaggle, ghi khoảng cách Kaggle chưa biết và lưu bản tốt nhất đã đo local.
- Giao hồ sơ, trạng thái mục tiêu và phép thử tiếp theo cho cả nhóm. Thao tác gửi báo cáo cho giảng viên cần yêu cầu rõ của người dùng.
