# SB-E02 · Runner đánh giá local

| Mục | Giá trị |
| --- | --- |
| Trạng thái mã | `IN_PROGRESS` |
| Phụ trách | Codex, vai trò đánh giá của thành viên 2 |
| Phạm vi đã nghiệm thu | Ngày 2 · Lệnh `run` và smoke đối chứng trên hai layout |
| Ngày nghiệm thu phần ngày 2 | 30/11/2026, giờ Việt Nam |
| Round nghiệm thu | `r02` |
| Git HEAD đầu vào | `e09903c94f27b0c729bd01e9759fe3538856c9da` trên `work/ngay-2` |
| Phụ thuộc | [SB-E01](SB-E01.md) · [SB-P01](SB-P01.md) · [Kiểm tra lại baseline sau SB-P02](SB-P02.md) |

## Thay đổi

Runner dùng evaluator và `SimulationTracker` của starter kit. Mỗi cặp và preset có môi trường, tracker và policy riêng. Action được kiểm tra shape, dtype, độ hữu hạn và cận tại đầu vào simulator. Chế độ chạy tắt snapshot, metrics file và xuất đồ họa. Summary ghi điểm, số bước có người, thời gian và ba phần phạt có trọng số `0.6`, `0.2`, `0.2`. `--workers` mặc định là 1. Khi tăng số worker, các rollout chạy trong tiến trình riêng với cấu hình Gin độc lập. [Runner](../../smart_buildings/team_eval.py)

Manifest lưu cấu hình preset, commit đầu vào, trạng thái worktree cùng SHA-256 của runner, simulator, policy và input từng cặp. SHA-256 của tệp văn bản chuẩn hóa CRLF thành LF để kiểm tra lại trên các máy. Mỗi đường dẫn trong tập tệp hash tính từ gốc repo. Hai hash của manifest kịch bản khớp bằng chứng SB-E01, gồm hash chuẩn hóa `ec23e3551abfe3c1926a6b3f0a5c6d5214b9e231b9a96e2c5e7bcb2669e47bdc` và hash byte gốc `c0d4761a0a1b75fa5473ce534af3fc98a56a8b6434ba1c841d49e0af1930edee`. [Run manifest](../../results/sb/r02-runner-smoke/run_manifest.json)

## Lệnh và môi trường

Dùng `.venv` Python 3.12.16 trên Windows 11 x64. Cả 22 phiên bản runtime khớp SB-E01 và `uv pip check` xác nhận 82 gói tương thích. Git tree simulator vẫn là `bcb7e1f547bdedf50e2b05573fb83f30489996d2`. Mã PID và adapter khớp các SHA-256 của SB-P02 tại HEAD đầu vào. Kiểm thử action trực tiếp với lớp trong snapshot starter kit `1fb75606d12e016463fbc63de704967c5b2bf9d5` đạt trên cả hai layout. Runner ngày 2 được chạy từ worktree, với SHA-256 chuẩn hóa `0b4f4fb511152242327271cf1453bf6ca99b96d3ed034b9b88ab500a534e0c8c`. [Log đối chứng starter kit](../../results/sb/r02-runner-smoke/starter-action-parity.log) · [Đối chiếu phiên bản](../../results/sb/r02-runner-smoke/verification.json)

Chạy từ gốc repo. Chọn thư mục run mới khi chạy lại để giữ bằng chứng hiện có.

```powershell
$py = '.\.venv\Scripts\python.exe'
$manifest = 'docs/trien-khai/scenarios-v1.json'
$run = 'results/sb/r03-runner-smoke'
$env:MPLBACKEND = 'Agg'
& $py -m smart_buildings.team_eval run --manifest $manifest --split smoke --presets pid_water baseline --steps 2 --results-dir $run --workers 1 --components
& $py -m unittest -v smart_buildings.team_eval_test smart_buildings.baselines.transfer_policy_test smart_buildings.smart_control.simulator.return_air_mixing_test smart_buildings.smart_control.simulator.boiler_energy_balance_test
```

## Đối chiếu nghiệm thu ngày 2

| Tiêu chí | Kết quả | Bằng chứng |
| --- | --- | --- |
| Chạy headless và lưu đủ manifest, summary, log, thời gian và ba phần phạt | Đạt. Cả 4/4 lượt chạy đủ 2 bước với `status: ok`. Mỗi thư mục chỉ có summary, log và CSV với hai dòng dữ liệu. | [Log CLI](../../results/sb/r02-runner-smoke/cli.log) · [Run manifest](../../results/sb/r02-runner-smoke/run_manifest.json) · [Kiểm tra đầu ra](../../results/sb/r02-runner-smoke/verification.json) |
| Đối chiếu `pid_water` và `baseline` trên hai layout | Đạt. Action khớp từng phần tử ở cả hai bước của từng layout. Mọi số liệu chấm điểm và CSV thành phần đều khớp theo cặp. Các dòng CSV cũng khớp runner gốc trong SB-E01. | [Kiểm thử](../../smart_buildings/team_eval_test.py) · [Log test](../../results/sb/r02-runner-smoke/test.log) · [Kết quả đối chiếu](../../results/sb/r02-runner-smoke/verification.json) |
| Kiểm tra công thức, action và xử lý lỗi rollout | Đạt. 19/19 kiểm thử runner, policy và simulator. Kiểm thử từ chối NaN, shape hoặc dtype sai, action ngoài cận, sai dấu và thiếu bước. Lượt hai worker ghi lỗi cho một ca thiếu `config.gin`, hoàn tất hai ca độc lập và trả mã 1. | [Log test](../../results/sb/r02-runner-smoke/test.log) · [Log CLI khi thiếu input](../../results/sb/r02-runner-missing-input/cli.log) · [Summary ca lỗi](../../results/sb/r02-runner-missing-input/building_missing/no_weather/baseline/summary.json) |

| Kịch bản | Action liên tục, rời rạc | Bước mỗi preset | Bước có người | Điểm và ba phần phạt mỗi preset | Giây/bước `pid_water` / `baseline` | Summary |
| --- | --- | ---: | ---: | --- | ---: | --- |
| `building_train_1/fairbanks_1` | `(92,)`, `(5,)` | 2 | 0 | `0.0` · `0.0 / 0.0 / 0.0` | 1.234 / 1.261 | [pid_water](../../results/sb/r02-runner-smoke/building_train_1/fairbanks_1/pid_water/summary.json) · [baseline](../../results/sb/r02-runner-smoke/building_train_1/fairbanks_1/baseline/summary.json) |
| `building_train_8/phoenix_4` | `(71,)`, `(4,)` | 2 | 0 | `0.0` · `0.0 / 0.0 / 0.0` | 0.717 / 0.906 | [pid_water](../../results/sb/r02-runner-smoke/building_train_8/phoenix_4/pid_water/summary.json) · [baseline](../../results/sb/r02-runner-smoke/building_train_8/phoenix_4/baseline/summary.json) |

Thời gian mỗi bước đo quanh `tracker.step()`. `wall_seconds` gồm cả nạp môi trường, khởi tạo và ghi CSV. Cửa sổ smoke hai bước đều có occupancy bằng 0, nên kết quả dùng để xác nhận tích hợp. Công thức ba phần phạt có test riêng với reward khác 0. Round `r01` là lượt chạy thử trước khi chốt runner. Round `r02` dùng làm bằng chứng nghiệm thu.

## Tiếp tục

Ngày 3 của SB-E02 dùng run manifest và bốn summary ở round `r02` để hoàn thiện `compare` và `--resume`. Nghiệm thu phần ngày 3 gồm ghép đủ cặp, chặn xung đột fingerprint, chặn kết quả ngắn khi yêu cầu full episode và chứng minh resume chạy lại đúng ca thiếu hoặc lỗi. [Lịch](../trien-khai/LICH-THUC-HIEN.md) · [Phiếu SB-E02](../trien-khai/DANH-GIA.md#sb-e02)
