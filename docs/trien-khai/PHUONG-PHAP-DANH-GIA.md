# Môi trường và phương pháp đánh giá

<a id="moi-truong"></a>
## Môi trường

Chạy các ví dụ PowerShell từ thư mục gốc repo. Dùng Python 3.12 và phiên bản thư viện trong `pyproject.toml`. Tại thời điểm soạn, môi trường `.venv` dùng được với Python 3.12.16. `uv pip check` đạt và `uv lock --check --offline` báo `uv.lock` thiếu thay đổi ở extra `learned`. Ưu tiên kiểm tra môi trường sẵn có. Khi cần cài mới, dùng đường cài CI từ `pyproject.toml`. [Dependency pins](../../pyproject.toml) · [CI](../../.github/workflows/ci.yml)

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py --version
& $py -c "from importlib.metadata import version; print({n: version(n) for n in ('numpy', 'numba', 'pandas', 'gin-config')})"
$env:MPLBACKEND = 'Agg'
```

Với máy chưa có môi trường dùng được, chạy bằng Python 3.12 đã cài. Trên Linux dùng `python3.12 -m venv .venv` và `.venv/bin/python`.

```powershell
py -3.12 -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -e .
& $py -m pip check
```

Venv tạo bằng uv có thể dùng `uv pip check --python $py` để kiểm tra. Với môi trường cục bộ có binary uv đã chuẩn bị ở `artifacts/setup/uv/bin/uv.exe`, có thể gọi binary đó khi uv trên PATH không chạy được. Ghi cách cài, chuỗi phiên bản, trạng thái lock và lệnh thực tế. Giữ các pin phù hợp runtime Kaggle khi chốt phiên bản.

## Giai đoạn và bộ kịch bản

[scenarios-v1.json](scenarios-v1.json) chỉ chứa kịch bản public training trong repo. Tập `dev` và `holdout` tách theo tòa nhà. `all` là hợp của hai tập, khớp 30 cặp của [training_set.yaml](../../smart_buildings/training_set.yaml). Thử giả thuyết và xem log chi tiết trên `dev`. Mở số liệu `holdout` sau khi đã đóng shortlist.

| Tập | Số cặp | Bước mỗi cặp | Mục đích |
| --- | ---: | ---: | --- |
| `smoke` | 2 | 2–24 | Kiểm tra import, action và chạy trên hai layout khác nhau. |
| `screen` | 5 | 1.152 | Xếp thứ tự thử tiếp ở lạnh, nóng và ôn hòa. Nếu thiếu bước có người ở một ca, chạy lại cả bảng cùng 2.016 bước. |
| `dev` | 20 | 8.640 | Thống kê đủ 30 ngày theo kịch bản để phân tích và hoàn tất bảng `all`. |
| `holdout` | 10 | 8.640 | Chọn preset trên hai tòa nhà giữ riêng `building_train_2` và `building_train_7`. |
| `all` | 30 | 8.640 | Kết quả đầy đủ trên bộ training ship cùng repo cho preset đã chọn. |

Các bước đầu tiên luôn được tính. Mỗi cặp bắt đầu từ một simulator và policy mới. Với đánh giá trực tiếp, dùng cùng config, phiên bản code mô phỏng, dữ liệu weather, input, bước và quy trình khởi tạo cho baseline lẫn candidate. Mô phỏng của cuộc thi là deterministic cho cùng policy và kịch bản. Dùng ngân sách lần chạy cho thêm điều kiện vật lý. [Cách chấm chính thức](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/overview)

## Metric và cách đọc kết quả

Tổng reward của kịch bản `s` là `R_s = sum(r_t)`. Đặt `N_s` bằng số bước dự kiến đã hoàn tất. Điểm một kịch bản là `abs(R_s / N_s)`. Điểm một tập là trung bình số học của các điểm kịch bản, mỗi kịch bản có trọng số bằng nhau. Do reward luôn không dương, có thể kiểm tra bằng `-R_s / N_s`. Giá trị thấp hơn tốt hơn.

Ghi cả ba cấu phần phạt đã nhân trọng số ở đơn vị trên mỗi bước. Dùng `r_t = 0.6*p_t - 0.2*c_t - 0.2*e_t` với `p_t` là normalized productivity regret không dương, `c_t` là normalized chi phí năng lượng và `e_t` là normalized carbon. Đối chiếu tổng phạt thành phần với điểm kịch bản trong sai số số học. Lấy giá trị từ reward gốc của simulator. [Cấu phần reward](https://smart-buildings-2026.github.io/competition/competition.html)

```text
comfort_loss = -0.6 * sum(normalized_productivity_regret) / N_s
energy_loss  =  0.2 * sum(normalized_energy_cost) / N_s
carbon_loss  =  0.2 * sum(normalized_carbon_emission) / N_s
delta        = candidate_score - reference_score
```

Báo cáo số cặp hợp lệ, từng cặp, trung bình chưa làm tròn, ca tệ nhất, `delta` từng cặp và breakdown theo khí hậu. Breakdown phục vụ chẩn đoán. Dùng trung bình toàn tập để xếp hạng. Điểm public/private lấy từ bản nộp đã chấm của đúng đội. Lưu cả độ chính xác mà hệ thống hiển thị và rubric quy định nếu có. [Kaggle Leaderboard](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/leaderboard)

`score_leaderboard.py` đọc thư mục kết quả chuẩn của starter kit cùng baseline đi kèm. Hãy kiểm tra số cặp thực tế dù đã truyền `--expect 30`, vì phiên bản hiện tại có thể chỉ in `INCOMPLETE`. Dùng scorer ghép cặp của SB-E02 khi so các preset mới hoặc khi dùng bộ tòa nhà mới. [Local scorer](../../score_leaderboard.py)

<a id="lenh-hien-co"></a>
## Lệnh hiện có trong repo

Smoke baseline chính thức bằng CLI. Mỗi lệnh phía dưới chỉ chọn một cặp đã được tạo sẵn.

```powershell
$py = '.\.venv\Scripts\python.exe'
$env:MPLBACKEND = 'Agg'
& $py -m smart_buildings.evaluate --policies pid_water --buildings building_train_1 --weathers fairbanks_1 --steps 2 --results-dir results/sb/r01-starter-smoke
& $py -m smart_buildings.evaluate --policies pid_water --buildings building_train_8 --weathers phoenix_4 --steps 2 --results-dir results/sb/r01-starter-smoke
& $py -m smart_buildings.smart_control.simulator.return_air_mixing_test
& $py -m smart_buildings.smart_control.simulator.boiler_energy_balance_test
```

Đối chiếu độc lập sau khi `transfer` đã trỏ tới preset được chọn. Chạy lệnh này khi cần kiểm tra đường chạy gốc hoặc tái lập so với snapshot của starter kit. CLI gốc lưu CSV và biểu đồ. Runner ở SB-E02 dùng cho các lượt A/B thường xuyên.

```powershell
& $py -m smart_buildings.evaluate --policies transfer --steps 8640 --results-dir results/sb/r01-starter-full
& $py score_leaderboard.py results/sb/r01-starter-full --policy transfer --expect 30
```

## Hợp đồng đầu ra của runner SB-E02

Đây là phần đặc tả để triển khai SB-E02. CLI `smart_buildings.team_eval` dùng giao diện trong [phiếu SB-E02](DANH-GIA.md#sb-e02).

```text
results/sb/<run>/
  run_manifest.json
  <building>/<weather>/<preset>/
    summary.json
    run.log
    reward_components.csv    nếu yêu cầu theo dõi từng bước
  ...                       một thư mục cho mỗi cặp–preset
```

- `run_manifest.json` ghi `schema_version`, commit, tình trạng đổi tệp, Python, các phiên bản gói, simulator hash, manifest hash, hash input mỗi cặp, preset và config chính xác, hash policy theo preset, bước, danh sách cặp và thời điểm tạo. Hash dùng SHA-256. Tính hash code và config theo danh sách đường dẫn tương đối ổn định để tái kiểm tra trên máy khác.
- `summary.json` giữ các khóa của scorer gốc `policy`, `total_steps`, `total_reward` và `avg_reward`. Thêm `case`, `case_sha256`, `policy_sha256`, `simulator_sha256`, `occupied_steps`, `seconds_per_step`, `wall_seconds`, `comfort_loss`, `energy_loss`, `carbon_loss`, `score` và `status`. `policy` dùng tên preset đã chạy. `status` là `ok` hoặc `error`. Một summary `ok` có đầy đủ trường, số hữu hạn và đúng số bước. Ghi lỗi kèm log nếu ca không hoàn tất rồi tiếp tục các ca độc lập.
- `comparison.json` và `comparison.csv` ghi từng hàng kịch bản–preset, đủ ba thành phần và `delta` theo preset đối chứng khi có. JSON có `steps`, `runs` (đường dẫn, hash và ID run), `rows`, `issues` và `summaries`. Mỗi entry `summaries` có `preset`, `n_cases`, `mean_score`, `worst_case` và `worst_case_score`. Hàng lỗi giữ trạng thái thật. Giữ đầy đủ độ chính xác trong JSON để tái tính xếp hạng.
- Viết summary hoàn chỉnh qua tệp tạm rồi đổi tên. `--resume` tái dùng kết quả `ok` khớp kịch bản, cấu hình, source hash, môi trường và số bước, đồng thời chạy lại ca thiếu hoặc lỗi. Lưu log lỗi trước khi thử lại. Khi thư mục có manifest khác, mở run mới để giữ lịch sử.

Giữ video và snapshot lưới tắt khi benchmark. Đo thời lượng thực tế theo ca trước khi tăng số worker. Một vòng thử ngắn ngày 29/11 chạy tám tiến trình đồng thời trên máy nhóm mất khoảng 4,7 phút cho mỗi rollout 1.152 bước. Ước lượng mới theo kích cỡ tòa nhà và số worker được cấp, rồi ghi thời gian hoàn thành quan sát được.

<a id="ket-qua-tham-do"></a>
## Kết quả thăm dò

Các số sau được đo ngày 29/11/2026 bằng Python 3.12.16, simulator ở `5270c0f`, `SimulationTracker` và `run_policy` của repo. Mỗi lượt chạy 1.152 bước trên `building_train_8`, có 469 bước dương occupancy trong từng kịch bản. Dùng chúng để chọn giả thuyết cần kiểm tra tiếp. SB-E03 và SB-E04 tạo artifact tái lập cho các quyết định phát hành.

| Variant thử trong phiên Python | `fairbanks_8` | `phoenix_4` |
| --- | ---: | ---: |
| `PIDWaterResetPolicy` gốc | 0.06195474 | 0.11871715 |
| Chỉ đặt `RESET_FULL_K = 2.0` như nhánh thử | 0.05724682 | 0.17151116 |
| Chỉ đặt `USE_SENSOR_BAND = True` | 0.06217374 | 0.15474377 |
| `USE_SENSOR_BAND = True` và `USE_WORST_ZONE = True` | 0.09729906 | 0.16508296 |

Ở Phoenix, baseline có phạt tiện nghi `0.06964`, năng lượng `0.03485` và carbon `0.01423` theo mỗi bước. Ở Fairbanks, bật cả hai cờ làm phạt tiện nghi giảm từ `0.03314` xuống `0.02891` trong khi tổng phạt năng lượng và carbon tăng từ `0.02881` lên `0.06839`. Ưu tiên đo tác dụng của lịch điều hòa sớm và áp quạt có phản hồi theo nhu cầu.

