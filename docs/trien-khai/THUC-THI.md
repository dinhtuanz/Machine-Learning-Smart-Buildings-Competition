# Thực thi một mã công việc

Nhận mã từ [mục lục triển khai](README.md#ma-cong-viec), mở phiếu tương ứng và dùng [phương pháp đánh giá](PHUONG-PHAP-DANH-GIA.md) cho các phần chạy simulator. Mã `SB-Pxx` thuộc policy, `SB-Exx` thuộc đánh giá và `SB-Kxx` thuộc tích hợp Kaggle.

## Cách AI đi từ yêu cầu tới kết quả

1. **Đọc trạng thái thực tế.** Từ repo gốc, chạy `git status --short --branch` và `git rev-parse HEAD`. Kiểm tra tệp đã có, hồ sơ `docs/experiments/<MÃ>.md` và đúng phiên bản các đầu ra phụ thuộc. Bảo toàn thay đổi đang làm của người khác. Khi cần thử trên nhánh khác, dùng checkout hoặc worktree riêng phù hợp với quyền ghi.
2. **Giải quyết đầu vào.** Tận dụng kết quả có đủ phiên bản, preset, kịch bản, bước và tiêu chí chất lượng để dùng lại. Nếu phụ thuộc kỹ thuật còn thiếu, thực hiện phần cần thiết trong phạm vi yêu cầu và ghi kết quả cho mã đó. Dùng thông số mặc định trong phiếu khi người dùng chỉ gửi mã. Áp dụng điều kiện kích hoạt cho mã vòng sau.
3. **Làm đầu ra thực tế.** Sửa những đường dẫn thuộc phiếu, chạy qua entry point thật và kiểm tra kết quả thường gặp lẫn trường hợp lỗi ghi trong phiếu. Tuân thủ [quy trình Git của nhóm](../../CONTRIBUTING.md). Viết hồ sơ ngay khi có kết quả trung gian để phiên khác có thể tiếp tục.
4. **Theo dõi đến khi có kết quả.** Với lệnh local dài hoặc Kaggle đang chạy, kiểm tra lần lượt log, bằng chứng tiến độ và trạng thái cuối. Khi lỗi có thể sửa, xác định nguyên nhân, sửa và tiếp tục từ các cặp kịch bản đã xác nhận. Ghi riêng kết quả của từng phiên bản. Khi sắp tới hạn và một bước cần chờ hệ thống bên ngoài, lưu job ID và thời điểm kiểm tra được.
5. **Đối chiếu và bàn giao.** Kiểm tra từng tiêu chí trong phiếu bằng tệp, lệnh, số liệu hoặc trạng thái hệ thống. Ghi các quyết định mặc định đã dùng, sau đó tóm tắt mã, trạng thái và đường dẫn bằng chứng.

Trước khi thao tác trên Kaggle, đọc quyền của phiên và phạm vi ủy quyền cho lần nộp, tải artifact lên hoặc chọn bản cuối. Dùng quyền đã được cấp cho đúng hành động và đúng đội. Khi còn thiếu một bước đăng nhập, chấp thuận thể lệ hoặc quyền nộp, hoàn tất phần local và ghi thao tác cụ thể mà tài khoản có quyền cần thực hiện.

## Trạng thái

| Trạng thái mã | Điều kiện |
| --- | --- |
| `IN_PROGRESS` | Đã bắt đầu, còn bước có thể làm hoặc đang chờ lượt chạy đã khởi động. |
| `DONE` | Đầu ra tồn tại, mọi tiêu chí có bằng chứng, có thể tiếp tục các mã phụ thuộc. |
| `BLOCKED` | Còn một phụ thuộc cụ thể ngoài quyền hoặc khả năng hiện tại. Hồ sơ có kết quả phần độc lập và điều kiện để tiếp tục. |
| `SKIPPED` | Điều kiện của nhánh tùy chọn chưa xảy ra hoặc đích đã được xác nhận qua đường ngắn hơn. Ghi bằng chứng cho quyết định bỏ qua. |

Kết luận về **điểm** dùng một trường riêng. `MET` khi điểm đúng leaderboard và phiên bản đáp ứng mốc đã giao. `ABOVE_TARGET` khi Kaggle có điểm hợp lệ cao hơn mốc. `UNVERIFIED` khi chưa có điểm phù hợp. Một mã thử nghiệm có thể đạt `DONE` với kết luận ứng viên bị loại hoặc `ABOVE_TARGET`.

## Cách ba người dùng chung repo

- Mỗi mã có một người phụ trách ghi trong hồ sơ. Khi làm song song, dùng nhánh theo mã, chẳng hạn `feat/sb-p02-precondition`, và đường dẫn run khác nhau. Gộp thay đổi theo thứ tự phụ thuộc để người chạy A/B biết chính xác policy nào được dùng.
- Code và báo cáo ngắn vào repo. Rollout, parquet, zip, wheel và log lớn vào `results/` hoặc `artifacts/`. Hồ sơ có đường dẫn tương đối hoặc vị trí tài nguyên riêng tư và hash khi giao qua máy khác.
- Lưu nguồn từ starter kit bằng URL, commit và các tệp dùng lại. Ghi rõ phần do nhóm tự viết và giữ [LICENSE](../../LICENSE), [NOTICE](../../NOTICE). Giữ credential và dữ liệu giới hạn quyền trong công cụ quản lý bí mật hoặc chỗ lưu riêng đã được phép.
- Chia lượt chạy theo preset hoặc tập kịch bản, mỗi máy dùng `--results-dir` riêng. Dùng `--workers` để chạy song song trong một máy. Ghép các thư mục qua `compare --results-dir` sau SB-E02. Khi các máy khác OS hoặc phiên bản gói, xác minh bằng một cặp đối chứng trước khi gộp.
- Tái chạy cùng mã theo round `r01`, `r02` và tiếp tục tăng. Tạo thư mục run mới nếu source, tập dữ liệu, tham số hoặc số bước thay đổi. Ghi thêm lượt chạy vào hồ sơ cũ để giữ lịch sử.

## Cấu trúc bàn giao

| Vị trí | Nội dung |
| --- | --- |
| `docs/experiments/<MÃ>.md` | Kết quả và nghiệm thu. Dùng tên mã viết hoa, ví dụ `docs/experiments/SB-E03.md`. |
| `results/sb/<round>-<stage>/` | Run manifest, summary từng kịch bản, bảng so sánh và log theo cấu trúc đã định. |
| `artifacts/sb/<round>-<release>/` | Gói notebook, zip code, manifest phát hành và preflight. |
| `submission/` | Nguồn đóng gói, nguồn notebook và lựa chọn phát hành của nhóm sau khi các mã tương ứng được triển khai. |

Mở rộng [mẫu thí nghiệm](../EXPERIMENT_TEMPLATE.md) bằng mẫu dưới đây. Các giá trị trong dấu `<>` là trường cần điền bằng bằng chứng từ lần thực thi.

```markdown
# SB-<MÃ> · <Tên công việc>

- Trạng thái mã: <IN_PROGRESS | DONE | BLOCKED | SKIPPED>
- Người phụ trách và ngày giờ: <tên/giờ Việt Nam kèm UTC khi liên quan Kaggle>
- Round: <r01>
- Baseline và phiên bản candidate: <commit, preset, config, source hash>
- Nguồn đầu vào và phụ thuộc: <hồ sơ và artifact đã xác minh>
- Kết luận đích điểm: <MET | ABOVE_TARGET | UNVERIFIED> nếu áp dụng

## Thay đổi và quyết định

<Đã làm gì, giá trị mặc định nào được dùng, giả thuyết hoặc lý do>

## Lệnh và môi trường

<Python, gói, OS/hardware, câu lệnh, simulator, manifest và số bước>

## Đầu ra và nghiệm thu

| Tiêu chí từ phiếu | Kết quả thực | Bằng chứng |
| --- | --- | --- |
| <tiêu chí> | <đạt, lỗi hoặc đang chờ cùng số liệu nếu có> | <tệp, log, URL hoặc ID> |

## Thí nghiệm hoặc Kaggle

<Bảng so sánh có cặp đối chứng, kịch bản tệ nhất, cách tính điểm>
<Nếu có lượt nộp, ghi commit, hash gói, notebook version, submission ID, score và nguồn>

## Tiếp tục

<Mã mở khóa, các tác vụ còn lại hoặc điều kiện và lệnh chạy tiếp>
```

## Chẩn đoán khi bị chậm hoặc lỗi

| Triệu chứng | Hành động |
| --- | --- |
| `uv sync --locked` báo lock cần cập nhật | Dùng cài editable với các pin `pyproject.toml` theo [hướng dẫn môi trường](PHUONG-PHAP-DANH-GIA.md#moi-truong). Ghi nguồn phiên bản được dùng. |
| `transfer` cho action toàn 0 trên mọi observation | Xác nhận nhánh và chạy SB-P01. Đối chiếu class được đăng ký trong `POLICY_MAP`. |
| Sai chiều vector hoặc dtype | In shape, dtype và chỉ số từ metadata trên smoke hai tòa nhà. Kiểm tra map `AHU → vùng`, chỉ số áp fan và HWS. |
| Điểm zero trong đoạn rất ngắn | Kiểm tra `occupied_steps` và `total_steps`. Chạy sàng lọc đủ ngày có người rồi dùng full episode để chọn bản. |
| Run tốn RAM hoặc ổ đĩa | Dùng runner headless, giảm số worker, kiểm tra thư mục đang ghi và lưu log theo nhu cầu phân tích. |
| Run chỉ hoàn thành một phần | Kiểm tra dấu vân tay của run và `summary.json` từng cặp. Chạy lại cặp lỗi qua `--resume` rồi yêu cầu đủ tập trước khi tính điểm dùng để ra quyết định. |
| Điểm local thay đổi sau cập nhật code mô phỏng | Chạy lại cả baseline và candidate bằng cùng snapshot simulator và input. Ghi hai phiên bản để giải thích chênh lệch. |
| Kaggle chưa trả điểm hoặc báo lỗi | Mở đúng notebook version và trang Submissions. Kiểm tra log, contract và quota. Xử lý theo [SB-K03](KAGGLE.md#sb-k03) và [SB-K05](KAGGLE.md#sb-k05). |

