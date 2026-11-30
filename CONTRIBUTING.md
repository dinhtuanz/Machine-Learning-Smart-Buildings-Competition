# Làm việc nhóm

Repo dành cho nhóm 3 người tham gia [Smart Buildings Competition](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/overview).
`origin` là repo riêng tư của nhóm; `upstream` là starter-kit của ban tổ chức.
Giữ `LICENSE` và `NOTICE` khi phát triển từ mã nguồn gốc.

## Cài đặt

Dùng Python **3.12** để phù hợp bộ dependency của starter-kit. Với [uv](https://docs.astral.sh/uv/):

```powershell
uv sync --python 3.12 --locked --extra dev
uv run python -m smart_buildings.run_environment --building building_train_1 --weather fairbanks_1
```

Hoặc tạo venv bằng Python 3.12 rồi chạy `python -m pip install -e ".[dev]"` trong venv.
Khi lockfile chưa đồng bộ, dùng cách cài editable theo `pyproject.toml` và ghi cách cài trong hồ sơ. [Kiểm tra môi trường](docs/trien-khai/PHUONG-PHAP-DANH-GIA.md#moi-truong)
Không tự nâng NumPy/Numba: các phiên bản trong `pyproject.toml` được ghim theo môi trường Kaggle.

## Nhánh và pull request

Mỗi thay đổi có một nhánh ngắn hạn từ `main`; ví dụ `feat/occupancy-policy`,
`fix/action-layout`, `exp/temperature-reset` hoặc `docs/evaluation`.

```powershell
git switch main
git pull --ff-only origin main
git switch -c feat/occupancy-policy
# Sửa code, chạy kiểm tra, rồi commit.
git add smart_buildings/baselines/transfer_policy.py
git commit -m "Add occupancy-aware control policy"
git push -u origin feat/occupancy-policy
```

Mở PR về `main`, chờ CI và **1 thành viên khác duyệt**, rồi Squash and merge.
Không force-push hoặc xóa `main`. Nếu gói GitHub chưa hỗ trợ bảo vệ nhánh private,
đây là quy ước của nhóm; chưa có cơ chế chặn tự động trên máy chủ.
Người viết PR không tự duyệt PR của mình. Nhóm chỉ cần `main` và các nhánh công việc;
chưa cần thêm nhánh `develop`.

Phân công theo đợt, có thể luân phiên: một người phụ trách policy/model, một người
phụ trách đánh giá và thí nghiệm, một người phụ trách tích hợp và notebook nộp bài.
Tên và username hai thành viên còn lại sẽ bổ sung sau khi chủ repo cung cấp.

## Kiểm tra và đánh giá

CI dùng Python 3.12, kiểm tra dependency, biên dịch Python, chạy regression test
return-air mixing có sẵn và rollout **2 bước** trên một scenario. Đây là kiểm tra
khả năng chạy, không đo chất lượng policy và không thay thế full evaluation.

```powershell
uv run python -m smart_buildings.smart_control.simulator.return_air_mixing_test
uv run python -m smart_buildings.evaluate --policies transfer --buildings building_train_1 --weathers fairbanks_1 --steps 288
# Chạy đủ 30 scenario, mặc định 8640 bước, trước khi so điểm hoặc chọn submission.
uv run python -m smart_buildings.evaluate --policies transfer
uv run python score_leaderboard.py smart_buildings/results --expect 30
```

Mỗi thí nghiệm ghi commit, policy, tham số, seed nếu có, scenario, số bước và kết quả
theo [mẫu thí nghiệm](docs/EXPERIMENT_TEMPLATE.md). Không so trực tiếp điểm ở các
episode có số bước khác nhau. Kết quả chi tiết nằm ngoài Git; chia sẻ qua kho riêng
của nhóm hoặc Kaggle Dataset riêng tư và ghi đường dẫn trong báo cáo.

## Đồng bộ starter-kit

Người mới clone chỉ có `origin`; thêm remote gốc một lần:

```powershell
git remote add upstream https://github.com/smart-buildings-2026/starter-kit.git
```

Đưa cập nhật upstream qua nhánh và PR riêng để giữ các thay đổi của nhóm:

```powershell
git fetch upstream
git switch main
git pull --ff-only origin main
git switch -c chore/update-starter-kit
git merge upstream/main
# Giải quyết conflict, kiểm tra, rồi push và mở PR.
git push -u origin chore/update-starter-kit
```

Chọn **Create a merge commit** cho PR đồng bộ upstream để giữ quan hệ lịch sử;
dùng squash cho các PR công việc thông thường. Không push vào `upstream`.

## Trước khi nộp Kaggle

- Ba người tự đăng ký cuộc thi và lập cùng một đội trên Kaggle; quyền GitHub không tự tạo đội Kaggle.
- Đọc [Rules](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/rules) trực tiếp trên Kaggle để xác nhận giới hạn đội, số lượt nộp và chính sách chia sẻ. Các mục này chưa được xác minh từ repo.
- Chạy notebook với **Internet tắt**, chuẩn bị dependency/model qua tài nguyên Kaggle đính kèm; không dựa vào `git clone` hoặc tải package lúc chấm.
- Theo Overview đã kiểm tra ngày 2026-11-28: notebook CPU/GPU có giới hạn 9 giờ. Kiểm tra lại trang cuộc thi trước mỗi lần nộp.
- Ghi commit, phiên bản dataset/model, notebook version, validation score và leaderboard score cho từng submission.
- Giữ API key, `kaggle.json`, `.env`, checkpoint, dữ liệu riêng và kết quả rollout ngoài Git.

Giữ repo riêng tư trong quá trình thi. Chỉ chia sẻ với các thành viên đã được xác nhận
và công khai giải pháp theo điều lệ cuộc thi.
