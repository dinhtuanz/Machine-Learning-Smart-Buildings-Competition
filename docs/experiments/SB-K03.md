# SB-K03 · Lượt nộp baseline trên Kaggle

| Mục | Giá trị |
| --- | --- |
| Trạng thái mã | `IN_PROGRESS` |
| Đích điểm public `0.00950` | `UNVERIFIED` |
| Đội | `INT3405E1_TTQ` theo [contract SB-K01](../../submission/kaggle_contract.json), nộp từ `studentdoeskaggle` |
| Preset | `baseline` |
| Commit cơ sở | `b7c0927f111da78874dd233ad4703e9de06bdab5`, kèm sửa tích hợp notebook và preflight trong worktree |
| SHA-256 policy | `2835a3d401900a969114fee41c48b3d4ac17661a3fb0b8b029c505cb458b8dfb` |
| SHA-256 gói nộp | `9e4d61949516245de0fc0f6ae1695bfec1b4e83616a26df84186ba09efaa5e88` |
| SHA-256 notebook nhập | `7509c2f44f218a5ec5ce32d6502a14671ab12806116b1ff2f36f84e2bda29ccd` |

## Phiên bản Kaggle

| Phiên bản | Thời điểm | Kết quả quan sát |
| --- | --- | --- |
| [Version 1 · `376227463`](https://www.kaggle.com/code/studentdoeskaggle/smart-buildings-baseline-b7c0927/log?scriptVersionId=376227463) | 30/11/2026 20:42 giờ Việt Nam | Lượt `Save & Run All` dừng sau 26,8 giây. Python 3.13.18 đã tải đúng policy và input cuộc thi. Gateway báo `ImportError: cannot import name 'evaluate' from 'smart_buildings'` vì package trong gói của nhóm che package mô phỏng. |
| [Version 2 · `376229846`](https://www.kaggle.com/code/studentdoeskaggle/smart-buildings-baseline-b7c0927?scriptVersionId=376229846) | 30/11/2026 20:48:12 giờ Việt Nam (`2026-11-30T13:48:12Z`) | Gửi từ notebook riêng tư bằng `Submit to competition`, CPU, Internet Off, gắn input chính thức. [Submissions](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/submissions) hiển thị `Notebook Running`. Giao diện chi tiết chưa hiện submission ID riêng, điểm public hoặc runtime chấm. |

## Khắc phục và kiểm tra

- [Notebook nguồn](../../submission/smart-buildings.ipynb) mở rộng đường dẫn package `smart_buildings` tới simulator của ban tổ chức sau khi nạp policy của nhóm. [Preflight](../../submission/preflight.py) kiểm tra gateway fixture import `smart_buildings.evaluate` đúng từ input cuộc thi.
- Notebook nhập nhúng gói ZIP đã xác minh SHA-256 để chạy offline. Gói giữ `LICENSE` và `NOTICE`. [Manifest bản nộp](../../artifacts/sb/r02-kaggle-baseline/v2/release_manifest.json) · [Notebook nhập](../../artifacts/sb/r02-kaggle-baseline/v2/smart-buildings.ipynb)
- Preflight của bản nhập đạt action parity trên hai layout và kiểm tra Parquet bằng PyArrow. Bộ kiểm thử release và policy đạt 9/9. [Báo cáo preflight](../../artifacts/sb/r02-kaggle-baseline/v2/preflight_report.json) · [Log kiểm thử](../../artifacts/sb/r02-kaggle-baseline/v2/unittest.log)

Đối chiếu điểm, runtime và submission ID từ đúng hàng Version 2 khi Kaggle cập nhật trạng thái. Lượt `pid_water baseline` lúc 16:04 là một lượt khác và không dùng để kết luận điểm của Version 2.
