# Phiếu công việc của thành viên 2

Dùng [phương pháp đánh giá](PHUONG-PHAP-DANH-GIA.md), [manifest kịch bản](scenarios-v1.json) và [mẫu hồ sơ](THUC-THI.md). SB-E01 chạy được ngay. SB-E03 và SB-E04 dùng runner sẽ được tạo ở SB-E02.

## SB-E01

**Kiểm tra môi trường và khóa đầu vào đánh giá**

### Đầu vào và phạm vi

- `pyproject.toml`, CI hiện có, `training_set.yaml`, `scenarios-v1.json` và các kịch bản được ship trong repo.
- Bàn giao `docs/experiments/SB-E01.md` và log/summary ở `results/sb/r01-starter-smoke/`. Dùng các pin hiện tại và môi trường đã xác nhận.

### Thực hiện

1. Kiểm tra Python 3.12, NumPy, Numba, Gymnasium, Gin và các dependency runtime. Ưu tiên `.venv` đang dùng được. Chẩn đoán lockfile theo [hướng dẫn môi trường](PHUONG-PHAP-DANH-GIA.md#moi-truong). Nếu phải cài lại, dùng editable install với `pyproject.toml` như CI.
2. So tập hợp `dev ∪ holdout` với `training_set.yaml`, kiểm tra mỗi cặp duy nhất và `config.gin`, `config.yaml`, `floor_plan.npy`, `zone_map.npy` có thể đọc. Xác nhận các building trong hai tập rời nhau và `smoke`, `screen` nằm trong `dev`. Ghi commit và SHA-256 manifest.
3. Chạy bốn lệnh smoke và regression trong [lệnh hiện có](PHUONG-PHAP-DANH-GIA.md#lenh-hien-co). Xác nhận summary của hai kịch bản có 2 bước hữu hạn, ghi kích thước action và thời gian. Tính lại `0.05414` từ `baseline_returns.json` bằng trung bình `abs(total_reward / 8640)` qua 30 cặp.
4. Ghi cách chạy ở máy thứ hai, thư mục log và tình trạng CPU/worker. Định vị lỗi phụ thuộc hoặc path trước khi đánh giá dài.

### Nghiệm thu

- [ ] Môi trường mô phỏng import và chạy được với dependency đã ghim. Có chứng cứ kiểm tra gói và phiên bản Python.
- [ ] Manifest có đúng 20 cặp `dev`, 10 cặp `holdout`, 5 cặp `screen` và 2 cặp `smoke`. Hai tòa nhà giữ riêng được bảo toàn.
- [ ] Hai smoke và hai regression có đường dẫn đầu ra hoặc log. Báo cáo có điểm tham chiếu tính lại và lệnh chạy tái lập.

## SB-E02

**Tạo runner headless và trình so đối chứng**

### Đầu vào và phạm vi

- SB-E01, SB-P01 và code `load_hybrid_environment`, `create_building_meta_data`, `SimulationTracker` trong evaluator hiện tại. [Evaluator gốc](../../smart_buildings/evaluate.py)
- Tạo `smart_buildings/team_eval.py` và `smart_buildings/team_eval_test.py`. Lưu hồ sơ `docs/experiments/SB-E02.md`. Dữ liệu đầu ra tuân theo [hợp đồng runner](PHUONG-PHAP-DANH-GIA.md).

### Giao diện CLI cần triển khai

```powershell
$py = '.\.venv\Scripts\python.exe'
$manifest = 'docs/trien-khai/scenarios-v1.json'

& $py -m smart_buildings.team_eval run --manifest $manifest --split smoke --presets pid_water baseline --steps 2 --results-dir results/sb/r01-runner-smoke --workers 1 --components
& $py -m smart_buildings.team_eval compare --manifest $manifest --split smoke --presets pid_water baseline --results-dir results/sb/r01-runner-smoke --reference pid_water --output-dir results/sb/r01-runner-smoke/compare
& $py -m unittest smart_buildings.team_eval_test
```

- `run` nhận đúng các flag trên. Hai flag tùy chọn `--components` ghi reward từng bước và `--resume` chạy tiếp run tương thích. `--workers` mặc định `1`, giá trị nguyên dương.
- `--split` nhận `smoke`, `screen`, `dev`, `holdout` hoặc `all`. `all` lấy hợp `dev` và `holdout`. Đọc `scenarios_dir` từ manifest tính từ repo gốc. Manifest sinh mới ở SB-E05 dùng cùng trường. Tập rỗng được báo rõ khi yêu cầu chạy tập đó.
- `compare` đọc một hoặc nhiều thư mục sau `--results-dir`. Nhận danh sách `--presets` tường minh và `--reference` tùy chọn. `--require-full` yêu cầu đúng 8.640 bước. Luôn kiểm tra đầy đủ cặp của tập chỉ định, cùng số bước và simulator. Một lần so lỗi trả mã thoát khác 0 và ghi chẩn đoán các cặp thiếu, lỗi hoặc xung đột.

### Thực hiện

1. Với `pid_water` khởi tạo class tham chiếu từ starter kit. Với mọi tên khác khởi tạo `TransferPolicy` với preset tường minh. Khởi tạo mới môi trường, tracker và policy cho từng cặp. Với nhiều worker, dùng tiến trình riêng để mỗi tiến trình có cấu hình Gin độc lập.
2. Dùng simulator và tracker gốc với `capture_snapshots=False`, metrics file tắt khi đo và đồ họa/video tắt. Kiểm tra action thật tại ranh giới đầu vào env theo `action_spec`, dtype, cận và finite trước khi thực hiện một bước. Ghi tổng reward, thành phần, bước có người và thời gian từ cùng rollout.
3. Đọc và ghi manifest cùng summary theo chuẩn. Lấy hash input từ config, layout và dữ liệu thời tiết mà config dùng. Giữ đường dẫn tương đối ổn định khi tính hash. Khi có lỗi, ghi trường hợp lỗi, tiếp tục cặp độc lập và trả mã thoát báo run chưa đủ. `--resume` kiểm tra cả file component nếu được yêu cầu. Khi ghép nhiều nguồn, kiểm tra mỗi case dùng cùng hash đầu vào và cùng simulator trên mọi preset. Từng preset giữ cùng hash policy giữa các run. Trùng cặp có dữ liệu xung đột trả lỗi.
4. Với từng ô hợp lệ, đối chiếu `score`, tổng reward, từng phần phạt và trọng số như đặc tả. Chấp nhận sai số số học khi so thành phần với score, mặc định `rel_tol=1e-6` và `abs_tol=1e-8`. Báo động riêng nếu dữ liệu hữu hạn nhưng sai dấu theo contract hoặc nếu episode kết thúc quá sớm.
5. Viết test đơn vị cho công thức, ghép cặp, nhận diện thiếu/trùng, lỗi action, full episode gate và resume. Dùng test tích hợp smoke `pid_water`/`baseline` trên hai layout. Chạy lại smoke với `--resume` để xác nhận các cặp hợp lệ được tái dùng.

### Nghiệm thu

- [ ] Hai subcommand chạy đúng lệnh, có manifest, bốn summary smoke, component theo yêu cầu và bảng so sánh.
- [ ] Baseline và adapter cho kết quả đồng nhất trên smoke cùng nguồn. Test kiểm tra `--require-full` từ chối kết quả ngắn và runner từ chối NaN/sai shape.
- [ ] Resume chạy lại đúng cặp thiếu/lỗi. Ca lỗi và run trộn sai fingerprint được báo rõ bằng mã thoát và log. Bảng giữ được ba thành phần và đường dẫn run nguồn.

## SB-E03

**Sàng lọc biến thể trên kịch bản phát triển**

### Đầu vào và phạm vi

- Runner SB-E02 và các preset từ SB-P03. Chạy vòng đầu `r01` với `baseline`, `precondition`, `fan_reset` và `precondition_fan`.
- Bàn giao `results/sb/r01-screen/compare/shortlist.json`, bảng so sánh và `docs/experiments/SB-E03.md`.

### Thực hiện

1. Ghi revision/hash của policy, thông số từng preset, manifest và cặp đối chứng trước khi chạy. Giữ cùng runtime và horizon cho toàn bộ bảng.

```powershell
$py = '.\.venv\Scripts\python.exe'
$manifest = 'docs/trien-khai/scenarios-v1.json'
$presets = @('baseline', 'precondition', 'fan_reset', 'precondition_fan')
$screen = 'results/sb/r01-screen'

& $py -m smart_buildings.team_eval run --manifest $manifest --split screen --presets $presets --steps 1152 --results-dir $screen --workers 1 --components
& $py -m smart_buildings.team_eval compare --manifest $manifest --split screen --presets $presets --results-dir $screen --reference baseline --output-dir "$screen/compare"
```

2. Xác minh các summary có cùng số bước và từng kịch bản có `occupied_steps > 0`. Nếu cần nâng lên `2016` bước, dùng run mới tên `r01-screen-2016` cho cả bốn preset. Trỏ hồ sơ tới đường dẫn shortlist thực tế.
3. Xem score, breakdown và `delta` từng ca. Sắp xếp preset hợp lệ ngoài baseline theo mean chưa làm tròn, rồi theo worst case thấp hơn và tên preset theo thứ tự chữ cái nếu hòa. Giữ tối đa hai preset đứng đầu và baseline. Ghi lỗi action hoặc mức tăng phạt quan sát được để điều tra.
4. Ghi `shortlist.json` gồm `schema_version`, `round`, `manifest_sha256`, `simulator_sha256`, `source_revision`, `comparison_path`, `steps`, thứ tự xếp hạng và danh sách `entries`. Mỗi entry có `preset`, `config`, `policy_sha256`, `mean_score` và `worst_case_score`. Khóa shortlist trước khi mở kết quả holdout.

### Nghiệm thu

- [ ] Bảng có đủ 5 ca × 4 preset cùng điều kiện. Mọi ô dùng để xếp hạng có số liệu hữu hạn, đúng độ dài và có occupancy trong kịch bản.
- [ ] Shortlist tái tạo đúng từ bảng đối chứng. Có phân tích ít nhất một ca cải thiện hoặc một ca tệ hơn nếu đo được và giải thích chọn tối đa hai preset.
- [ ] Hồ sơ dẫn tới artifact và cho biết holdout có thể bắt đầu từ chính xác revision nào.

## SB-E04

**Đánh giá đầy đủ và chọn cấu hình**

### Đầu vào và phạm vi

- `shortlist.json` đã khóa ở SB-E03. Dùng baseline và các ứng viên trong shortlist.
- Bàn giao `results/sb/r01-holdout/compare/selection.json`, bảng holdout, bảng `all` cho preset thắng và `docs/experiments/SB-E04.md`.

### Thực hiện

1. Lấy đúng revision và preset của SB-E03. Thay `$shortlist` bằng đường dẫn đã ghi trong báo cáo nếu SB-E03 dùng 2.016 bước. Xác nhận hashes trước khi chạy cả 10 ca giữ riêng.

```powershell
$py = '.\.venv\Scripts\python.exe'
$manifest = 'docs/trien-khai/scenarios-v1.json'
$shortlist = 'results/sb/r01-screen/compare/shortlist.json'
$presets = @((Get-Content -Raw $shortlist | ConvertFrom-Json).entries | ForEach-Object { $_.preset })
$hold = 'results/sb/r01-holdout'

& $py -m smart_buildings.team_eval run --manifest $manifest --split holdout --presets $presets --steps 8640 --results-dir $hold --workers 1
& $py -m smart_buildings.team_eval compare --manifest $manifest --split holdout --presets $presets --results-dir $hold --reference baseline --require-full --output-dir "$hold/compare"
```

2. Xếp các preset theo mean holdout chưa làm tròn. Nếu hòa, chọn worst case nhỏ hơn rồi theo tên preset. So điểm ba cấu phần và ca xấu nhất với baseline, ghi rõ mọi ca xấu đi. Xác nhận đủ 10 cặp và cả 8.640 bước mỗi cặp. Giữ lựa chọn baseline nếu baseline có kết quả tốt nhất.
3. Xác nhận preset xếp đầu, chạy 20 cặp `dev` đầy đủ cho preset đó, ghép với 10 cặp đã chạy để có bảng 30. Chạy lại các cặp lỗi trước khi đóng.

```powershell
$ranking = (Get-Content -Raw "$hold/compare/comparison.json" | ConvertFrom-Json).summaries
$winner = ($ranking | Sort-Object mean_score, worst_case_score, preset | Select-Object -First 1).preset
if (-not $winner) { throw 'Cần bảng holdout hoàn chỉnh trước khi chọn preset.' }
$dev = 'results/sb/r01-dev'
& $py -m smart_buildings.team_eval run --manifest $manifest --split dev --presets $winner --steps 8640 --results-dir $dev --workers 1
& $py -m smart_buildings.team_eval compare --manifest $manifest --split all --presets $winner --results-dir $hold $dev --require-full --output-dir results/sb/r01-full
```

4. Viết `selection.json` với `schema_version`, `round`, `target_leaderboard`, `winner_preset`, `preset_config`, `source_revision`, `policy_sha256`, `simulator_sha256`, `manifest_path`, `manifest_sha256`, `holdout_score`, `holdout_cases`, `full_shipped_score`, `full_shipped_cases` và `evidence` chứa đường dẫn các bảng nguồn. Ghi bảng so với baseline và lý do chọn trong hồ sơ. Khi kết quả sát nhau, ghi độ nhạy theo từng tòa nhà.

### Nghiệm thu

- [ ] Mỗi preset trong shortlist có 10 cặp đối chứng đủ 8.640 bước. Preset thắng có đúng 30 cặp cùng source và horizon trong bảng `all`.
- [ ] Quyết định tái tạo được từ số chưa làm tròn và checksum đã ghi. Có đầy đủ ba thành phần, score của baseline và ca tệ nhất.
- [ ] `selection.json` đủ dữ liệu cho SB-P04. Hồ sơ ghi các kết quả cần làm tiếp cho dù winner là baseline.

## SB-E05

**Xác nhận vòng sau trên tòa nhà sinh mới**

### Đầu vào và phạm vi

- Quyết định trước từ SB-E04 và ứng viên đã khóa ở SB-P05. Nếu SB-P05 `SKIPPED` thì theo cùng nhánh và ghi lý do.
- Dùng generator chính thức và dải thời tiết do ban tổ chức cung cấp. Đặt dữ liệu sinh dưới `results/sb/r02-inputs/`, bảng so sánh dưới `results/sb/r02-holdout/`. Bàn giao `docs/experiments/SB-E05.md` và file quyết định mới dùng schema SB-E04.

### Thực hiện

1. Sinh tòa nhà theo thứ tự seed cố định. Chọn hai tòa nhà đầu tiên generator ghi thành công theo thứ tự seed. Nếu batch sinh dưới hai tòa nhà hợp lệ, tiếp tục theo batch seed kế tiếp và ghi seed bị loại. Chọn trước dải thời tiết. Danh sách dưới đây dùng các strip nằm ngoài 30 cặp ship theo manifest hiện tại. [Building generator](../../smart_buildings/run_floor_generator.py) · [Scenario generator](../../smart_buildings/run_scenario_generator.py)

```powershell
$py = '.\.venv\Scripts\python.exe'
$inputRoot = 'results/sb/r02-inputs'

& $py -m smart_buildings.run_floor_generator --seeds 1800 1801 1802 1803 1804 1805 --no-pdf --output-dir "$inputRoot/buildings"
$buildings = @(Get-ChildItem "$inputRoot/buildings" -File -Filter 'building_*.yaml' | Sort-Object Name | Select-Object -First 2 -ExpandProperty FullName)
if ($buildings.Count -ne 2) { throw 'Cần đủ hai building hợp lệ trước khi tạo scenario.' }
& $py -m smart_buildings.run_scenario_generator --buildings $buildings --weathers atlanta_4 denver_1 fairbanks_3 phoenix_2 singapore_2 --output-dir "$inputRoot/scenarios"
```

Khi kiểm tra các lệnh trên ở phiên bản repo ngày 29/11/2026, hai tòa nhà đầu tiên là `building_1800` và `building_1801`. Generator ghi đủ 10 cấu hình. Ghi lại tên và hash của lần tạo được dùng để đánh giá.

2. Tạo `$inputRoot/scenarios-v2.json` với `id` mới, `scenarios_dir` trỏ thư mục vừa tạo, `holdout` có 10 cặp theo tên thư mục và `dev`, `smoke`, `screen` để mảng rỗng. Ghi hash config, seed và weather. Dùng cùng manifest cho ứng viên và preset đang phát hành hoặc đang dẫn đầu.
3. Chạy `--split holdout --steps 8640` và `compare --require-full` theo mẫu SB-E04. Dùng cùng quy tắc xếp hạng. Khi bản mới thắng, hoàn tất bảng `all` trên 30 cặp ship theo `scenarios-v1.json`, ghi kết quả đó trong `selection.json` cùng bảng holdout mới. Khi preset cũ thắng, có thể tái dùng bảng 30 cặp cũ sau khi xác minh hashes.
4. Ghi kết luận vào hồ sơ và tạo `results/sb/r02-holdout/compare/selection.json`. Dùng lại SB-P04, SB-K04 và SB-K05 theo vòng mới nếu chọn ứng viên khác. Với vòng tiếp theo, dùng seed chưa được dùng và ghi dải thời tiết, revision, danh sách cặp trước khi chạy.

### Nghiệm thu

- [ ] Có hai layout mới, năm dải thời tiết, đủ mười cặp hợp lệ, cùng 8.640 bước cho từng preset trong bảng.
- [ ] Có kết quả đối chứng, quyết định có thể tính lại, nguồn bảng 30 cặp và hồ sơ rõ đường chạy hoặc lý do `SKIPPED`.

