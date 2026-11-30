# SB-K02 · Gói offline và notebook nộp bài của nhóm

| Mục | Giá trị |
| --- | --- |
| Trạng thái mã | `DONE` |
| Người thực hiện | Antigravity, vai trò tích hợp của thành viên 3 |
| Ngày nghiệm thu | 30/11/2026, 15:39 giờ Việt Nam (`2026-11-30T08:39Z`) |
| Round | `r01` (`artifacts/sb/r01-pilot/`) |
| Git HEAD đầu vào | `93f3d56b7eeda0738d14ed0955b187280776ff49` trên `work/ngay-2` |
| Preset pilot | `TransferPolicy(preset="baseline")` (`policy_sha256`: `2835a3d401900a969114fee41c48b3d4ac17661a3fb0b8b029c505cb458b8dfb`) |
| Phụ thuộc đã xác minh | [SB-K01](SB-K01.md) · [Contract](../../submission/kaggle_contract.json) · [SB-P01](SB-P01.md) |
| Kết luận đích điểm | `UNVERIFIED` (chờ chạy thật trên Kaggle ở SB-K03) |

## Thay đổi và quyết định

- Viết trình đóng gói [build_release.py](../../submission/build_release.py) nhận `--preset` (khớp `TransferPolicy.PRESETS`) và `--output-dir`. Trình đóng gói xác thực `kaggle_contract.json`, lấy có chủ đích các module tối thiểu để chạy `TransferPolicy` (`smart_buildings/__init__.py`, `smart_buildings/baselines/{pid.py,pid_plus.py,transfer_policy.py}`), `LICENSE`, `NOTICE`, `pyproject.toml`, `kaggle_contract.json`, sinh `release_config.json` tường minh cho preset và render `smart-buildings.ipynb`.
- Chuẩn hóa xuống dòng LF cho tệp văn bản, sắp xếp tên tệp theo thứ tự từ điển, cố định `ZipInfo.date_time = (2026, 1, 1, 0, 0, 0)`, `create_system = 3` và `external_attr = 0o644 << 16` để hai lần build cùng nguồn, preset và contract tạo cùng SHA-256 cho `smart-buildings-code.zip` và `smart-buildings.ipynb`. Ghi sidecar `smart-buildings-code.zip.sha256` và đầy đủ metadata (commit, dirty status, preset, tham số PID, hash từng tệp, contract, asset versions, dependency pins và trường `kaggle_runtime` chờ SB-K03) vào `release_manifest.json`.
- Viết notebook riêng của nhóm [smart-buildings.ipynb](../../submission/smart-buildings.ipynb) cho chế độ **CPU, Internet Off** theo contract: tự tìm `smart-buildings-code.zip` hoặc thư mục đã giải nén trên `/kaggle/input` / `/kaggle/working`, giải nén và chèn lên đầu `sys.path`, kiểm tra `release_config.json`, `TARGET_PRESET`, `EXPECTED_CONTRACT_SHA256`, Python `>= 3.12` và runtime package trước khi import `TransferPolicy`. Lớp adapter `CompetitionTransferPolicy(Policy)` kiểm tra đường dẫn module nguồn, ép kiểu observation an toàn, clip action theo `low`/`high` từ `action_spec`, rồi gọi `SmartBuildingsInferenceServer(CompetitionTransferPolicy).run(...)` và kiểm tra `submission.parquet` (`row_id`, `reward`, thứ tự cột, dtype, không null/NaN/dương).
- Viết trình preflight [preflight.py](../../submission/preflight.py) và bộ kiểm thử [build_release_test.py](../../submission/build_release_test.py): tách riêng bước kiểm tra hash manifest/zip, bước kiểm tra import & callable trong tiến trình sạch (loại gốc repo khỏi `sys.path`), và bước chạy toàn bộ cell của notebook đã render trong môi trường sạch với fixture `kaggle_evaluation` trên hai layout có action shape khác nhau (`building_train_1/fairbanks_1` và `building_train_8/phoenix_4`), đối chiếu action từng phần tử với `TransferPolicy` local và kiểm tra schema Parquet bằng PyArrow `26.0.1` cài tạm tại `artifacts/setup/pyarrow` (không thêm vào `pyproject.toml`).

## Lệnh và môi trường

Chạy từ gốc repo trên Windows 11 (`Windows-11-10.0.26200-SP0`), `.venv` Python `3.12.13` với 59 gói khớp pin `pyproject.toml` (`numpy==2.0.2`, `numba==0.60.0`, `pandas==2.3.3`, `gin-config==0.5.0`, `matplotlib==3.10.0`, `pyyaml==6.0.3`, ...). `uv pip check --python .\.venv\Scripts\python.exe` xác nhận toàn bộ 59 gói tương thích. PyArrow `26.0.1` cài tạm ở `artifacts/setup/pyarrow` phục vụ đọc/ghi và đối chiếu schema Parquet thật trong preflight.

```powershell
$env:MPLBACKEND = 'Agg'
$py = '.\.venv\Scripts\python.exe'

# 1. Build pilot hai lần để kiểm tra tái lập SHA-256
& $py submission/build_release.py --preset baseline --output-dir artifacts/sb/r01-pilot
& $py submission/build_release.py --preset baseline --output-dir artifacts/sb/r01-pilot-verify

# 2. Preflight sạch (giải nén, import/callable, chạy notebook trên 2 layout smoke, schema Parquet)
& $py submission/preflight.py --release-dir artifacts/sb/r01-pilot --steps 2 --require-pyarrow

# 3. Kiểm thử đơn vị và biên dịch
& $py -m unittest -v submission.build_release_test smart_buildings.baselines.transfer_policy_test
& $py -m compileall -q smart_buildings submission
uv pip check --python $py
```

## Đầu ra và nghiệm thu

| Tiêu chí từ phiếu | Kết quả thực | Bằng chứng |
| --- | --- | --- |
| Build hai lần từ cùng code và contract cho cùng hash gói code. Manifest khớp các file cần thiết và ghi đúng preset. | Đạt. Hai lượt build cho cùng SHA-256 gói code (`bb27851a4c821cc132324151265e10a039d684a6e4f20a46c76a08a85938ca22`, 30.947 byte) và cùng SHA-256 notebook (`0db526cbe341bfe1d5d67426433edb6ac47b08bf5d4eafbed0f54a73bdef4b5d`, 17.551 byte). Manifest ghi đúng `preset="baseline"`, commit đầu vào, trạng thái worktree chưa commit các tệp `submission/*` mới, 10 tệp trong zip, contract v9 và 22 pin dependency. | [Build release](../../submission/build_release.py) · [Manifest pilot](../../artifacts/sb/r01-pilot/release_manifest.json) · [Sidecar SHA-256](../../artifacts/sb/r01-pilot/smart-buildings-code.zip.sha256) · [Log đối chiếu 2 lần build](../../artifacts/sb/r01-pilot/repro-check.log) |
| Gói giải nén import được và có smoke hai layout. Notebook sạch, chạy từ asset đính kèm và kiểm tra được đầu ra theo contract trước khi nộp. | Đạt. Kiểm tra import sạch nạp `TransferPolicy` từ thư mục giải nén tạm (không qua gốc repo). Chạy đầy đủ cell notebook qua fixture `kaggle_evaluation` trên hai layout `building_train_1/fairbanks_1` (`(92,)`, `(5,)`) và `building_train_8/phoenix_4` (`(71,)`, `(4,)`), 2 bước mỗi layout, khớp từng phần tử action với `TransferPolicy(preset="baseline")` local. PyArrow `26.0.1` xác nhận `submission.parquet` có cột `["row_id", "reward"]`, kiểu `large_string` và `float`, 2 dòng hợp lệ. Kiểm thử lỗi schema Parquet, lỗi preset và kiểm thử parity policy đạt `9/9`. | [Notebook](../../submission/smart-buildings.ipynb) · [Preflight](../../submission/preflight.py) · [Kiểm thử](../../submission/build_release_test.py) · [Báo cáo preflight](../../artifacts/sb/r01-pilot/preflight_report.json) · [Log unittest](../../artifacts/sb/r01-pilot/unittest.log) |
| Có log preflight, version và thư mục bàn giao để bắt đầu SB-K03. | Đạt. Đầy đủ artifact pilot và log tại `artifacts/sb/r01-pilot/` (`smart-buildings-code.zip`, `smart-buildings-code.zip.sha256`, `smart-buildings.ipynb`, `release_manifest.json`, `preflight_report.json`, `preflight.log`, `repro-check.log`, `unittest.log`, `pip-check.log`). | [Log preflight](../../artifacts/sb/r01-pilot/preflight.log) · [Log pip check](../../artifacts/sb/r01-pilot/pip-check.log) · [Preflight report](../../artifacts/sb/r01-pilot/preflight_report.json) |

## Thí nghiệm hoặc Kaggle

| Mục kiểm tra | Kết quả đo được | Ghi chú |
| --- | --- | --- |
| `building_train_1/fairbanks_1` (2 bước, `baseline`) | Shape `(92,)`, `(5,)`, action parity `exact` | Fixture từ `HybridActionEnvironment`, `mean_abs_reward = 0.0` |
| `building_train_8/phoenix_4` (2 bước, `baseline`) | Shape `(71,)`, `(4,)`, action parity `exact` | Fixture từ `HybridActionEnvironment`, `mean_abs_reward = 0.0` |
| Parquet schema (`submission.parquet`) | 2 dòng, 828 byte, `row_id` (`large_string`), `reward` (`float`) | `schema_backend = pyarrow` (`26.0.1`), `inference_wall_seconds = 0.709` |
| Runtime đo thực tế trên Kaggle | `pending_sb_k03` (`measured_wall_seconds = null`) | Sẽ điền sau khi chạy notebook thật trên Kaggle ở SB-K03 |

## Tiếp tục

- Commit các tệp `submission/` mới và chạy lại `build_release.py` + `preflight.py` nếu cần `source.dirty = false` trước khi tải gói lên Kaggle.
- Mở **SB-K03**: tải `artifacts/sb/r01-pilot/smart-buildings-code.zip` thành Kaggle Dataset riêng tư của đội (hoặc gắn cùng `smart-buildings.ipynb`), bật **CPU**, tắt **Internet**, chạy Save Version và nộp khi có ủy quyền của nhóm để lấy điểm public baseline và đo wall time Kaggle thật.
