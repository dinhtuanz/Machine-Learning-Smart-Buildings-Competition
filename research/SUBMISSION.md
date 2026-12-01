# Nghiệm thu trên Kaggle

Với policy local đủ điều kiện, ghi ID và hash từ `research.loop status`,
kết quả L3/L4 và các dependency hoặc model weights cần lúc inference.
Nếu dùng tài nguyên bên ngoài, lưu nguồn, phiên bản và giấy phép. Kiểm
tra quy định hiện hành trước khi nộp. Theo overview, notebook bị giới hạn
9 giờ chạy và tắt Internet.
[Kaggle Overview](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/overview) ·
[Kaggle Rules](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/rules).

## Tích hợp notebook

1. Sao chép notebook chính thức và gắn input cuộc thi. Workspace có bản
   mẫu tại `results/preparation/kaggle/official-template-358058240.ipynb`.
   Kiểm tra mẫu hiện hành nếu gateway đã đổi.
   [Notebook chính thức](https://www.kaggle.com/code/ayushrai1114/transferpolicy-notebook).
2. Đưa các file policy trong manifest vào notebook hoặc input tài nguyên
   được phép. Đảm bảo Python import đúng source đã đo. Kiểm tra môi
   trường offline và giữ constructor/observation interface như bản local.
3. Giữ phần gọi inference server của mẫu chính thức. Bọc policy cùng hash
   theo mẫu dưới đây và thay import cho phiên bản cần kiểm tra.

```python
import sys

COMPETITION_DATA_FOLDER = "/kaggle/input/competitions/neurips-2026-smart-buildings/"
sys.path.append(COMPETITION_DATA_FOLDER + "kaggle_evaluation")

from kaggle_evaluation import smart_buildings_inference_server
from research.controllers.round_0001 import CandidatePolicy


class SubmissionPolicy(smart_buildings_inference_server.Policy):
    def __init__(self, building_meta_data, action_spec):
        super().__init__(building_meta_data, action_spec)
        self.controller = CandidatePolicy(building_meta_data, action_spec)

    def get_action(self, obs):
        return self.controller.get_action(obs)


smart_buildings_inference_server.SmartBuildingsInferenceServer(SubmissionPolicy).run(
    competition_data_folder=COMPETITION_DATA_FOLDER,
)
```

4. Chạy `Save & Run All` khi kiểm tra trên Kaggle. Xác minh gateway chạy
   tới cuối, thời gian còn dư và `/kaggle/working/submission.parquet` có
   cột `row_id` và `reward` như output mẫu. Ghi phiên bản notebook, thời
   lượng, thiết bị và hash source.

## Ghi điểm

Khi được người dùng cho phép nộp, ghi notebook version, submission ID,
source hash, ngày, điểm và phạm vi public hoặc private. Cập nhật
`kaggle_public_score` hoặc `kaggle_private_score` trong [trạng thái](state.json)
cho điểm tốt nhất đã quan sát và ghi bằng chứng trong báo cáo tương ứng.
Điểm public phản ánh phần test public. So từng loại điểm với mốc **0.00950**.
[Kaggle Leaderboard](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/leaderboard).
