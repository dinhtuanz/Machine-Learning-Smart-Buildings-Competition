# Phiếu công việc của thành viên 3

Một bản phát hành là một preset, một gói có hash và một notebook version có thể chạy lại. Mọi điểm Kaggle trong hồ sơ phải truy được đến submission ID của đội. Chạy CPU và tắt Internet theo yêu cầu Code Competition. Quy tắc, thời hạn, mẫu nộp và dữ liệu đính kèm được xác nhận trong SB-K01. [Kaggle Overview](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/overview) · [Kaggle Rules](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/rules)

## SB-K01

**Xác nhận thể lệ, đội và contract nộp bài**

### Đầu vào và phạm vi

- Dùng Overview, Rules, Data, Code và tài nguyên do ban tổ chức đăng. [Overview](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/overview) · [Rules](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/rules) · [Data](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/data) · [Code](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/code)
- Bàn giao `submission/kaggle_contract.json` và `docs/experiments/SB-K01.md`. Phiên có quyền tham gia của từng thành viên dùng để xác nhận tình trạng đội.

### Thực hiện

1. Xác nhận slug `neurips-2026-smart-buildings`, nhóm ba người, quota nộp, số bản được chấm cuối, thời hạn nhận thành viên, gộp đội, nộp và chọn bản cuối. Lưu thời gian UTC và giờ Việt Nam kèm nguồn và thời điểm đọc. Check mục Team để biết ba người đã nằm trong cùng đội chưa. Nếu cần thao tác chấp thuận hoặc đăng nhập thì ghi rõ bước và tài khoản thực hiện theo quyền hiện có.
2. Mở tài nguyên nộp của ban tổ chức. Ghi URL, chủ sở hữu, version, tên dữ liệu mà notebook cần đính kèm, đường dẫn chạy và giao diện chấm. Chốt tên module/class/callable, tham số, observation/action và cách khởi tạo mỗi episode. Ghi schema đầu ra bằng file mẫu hoặc hướng dẫn chính thức, gồm tên và vị trí file, cột, dtype, thứ tự khóa hoặc dòng, số dòng nếu áp dụng, cách harness tạo đầu ra. Với API chấm gọi policy, ghi phần nào do notebook xử lý và file nào do harness ghi.
3. Ghi `schema_version`, `competition_slug`, `verified_at_utc`, `sources`, `deadlines`, `limits`, `team_status`, `runtime`, `assets`, `policy_interface` và `submission_output` trong file contract. Ghi thông tin đã chứng thực bằng tài nguyên thật. Với trường chưa lấy được, dùng `null` cùng lý do và nguồn cần xác nhận trong hồ sơ.

Bản chụp API ngày 29/11/2026 lưu tại `results/public-leaderboard-2026-11-29T054444Z.json` nếu có trong máy. Bản chụp ghi đội tối đa 5, 5 lần nộp mỗi ngày, 2 bản được chấm cuối, CPU/GPU 540 phút và tên `submission.parquet`. Mốc vào và gộp đội trong bản chụp là **03/12/2026 23:59:59 UTC** (04/12, 06:59:59 giờ Việt Nam), khác mốc trong bản Overview đã lưu. Mốc cuối trong bản chụp là **15/01/2027 17:59:59 UTC** (16/01, 00:59:59 giờ Việt Nam). Dùng mốc sớm hơn khi lập lịch cho tới khi mở trang thi để xác nhận. Tên file trong bản chụp chỉ đủ để định danh sơ bộ. Lấy schema và đường chạy từ mẫu chính thức đã được xác nhận. [Kaggle Overview](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/overview) · [Kaggle Rules](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/rules)

### Nghiệm thu

- [ ] Có nguồn và thời điểm xác nhận cho quota, thời hạn, thiết lập CPU/Internet và trạng thái đội. Có hành động cụ thể cho thành viên nếu quyền tham gia còn thiếu.
- [ ] Contract đủ tài nguyên, version, interface và schema để viết notebook.

Nếu thiếu quyền xem mẫu, lưu phần đã kiểm tra và ghi `BLOCKED` cùng danh sách trường còn thiếu.

## SB-K02

**Tạo gói offline và notebook do nhóm sở hữu**

### Đầu vào và phạm vi

- Contract đã xác nhận của SB-K01 và `TransferPolicy` từ SB-P01. Dùng preset tường minh `baseline` để tạo phiên bản pilot.
- Tạo `submission/build_release.py`, `submission/smart-buildings.ipynb` và `docs/experiments/SB-K02.md`. Có thể dùng một test cục bộ cho lỗi schema và xây gói tái lập. Bản sinh ở `artifacts/sb/r01-pilot/`.

### Thực hiện

1. Viết trình đóng gói với CLI dưới đây. Resolve preset, code và config đã xác nhận. Đưa vào gói vừa đủ module hoặc wheel cần cho hạ tầng chấm, notebook và file license/notice liên quan. Lấy danh sách tệp có chủ đích. Ghi commit, thay đổi nguồn nếu có, tên preset và tham số, SHA-256 từng tệp, contract, dependency và phiên bản tài nguyên trong `release_manifest.json`. Ghi hash zip ở tệp bên cạnh. Sắp xếp tệp và chuẩn hóa metadata của zip để cùng nguồn, preset và contract cho cùng hash gói code.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py submission/build_release.py --preset baseline --output-dir artifacts/sb/r01-pilot
```

2. Tạo notebook riêng của nhóm đi từ dữ liệu/asset được đính kèm tới file mà harness yêu cầu. Kiểm tra đúng phiên bản gói, đường dẫn và dependency trước khi import. Điều chỉnh đường dẫn input/output theo contract và inject preset chính xác. Dùng môi trường Kaggle và wheel tương thích Linux/Python khi cần, cài offline từ asset đã được phép. Phần chấm chính chạy với nguồn local đã đính kèm.
3. Tách bước xác minh import và callable để thử sớm trên hai layout có action shape khác nhau. Chạy notebook hoặc entry point từ gói đã giải nén trong môi trường sạch, với dữ liệu mẫu đã xác nhận và đường dẫn giống Kaggle. Đối chiếu action với policy local cùng preset. Nếu contract có parquet, kiểm tra tên, cột, thứ tự và dtype bằng mẫu. Khi harness cần dữ liệu kín để chấm, kiểm tra bằng fixture được phép rồi dùng kết quả notebook thật ở SB-K03 để hoàn tất kiểm tra online.
4. Lưu preflight, lệnh, SHA-256 và phiên bản. Nếu runtime pilot chưa được đo trên Kaggle, để trường runtime đo thực tế ở trạng thái chờ trong hồ sơ. Khi có số đo, đưa vào SB-K03.

### Nghiệm thu

- [ ] Build hai lần từ cùng code và contract cho cùng hash gói code. Manifest khớp các file cần thiết và ghi đúng preset.
- [ ] Gói giải nén import được và có smoke hai layout. Notebook sạch, chạy từ asset đính kèm và kiểm tra được đầu ra theo contract trước khi nộp.
- [ ] Có log preflight, version và thư mục bàn giao để bắt đầu SB-K03.

## SB-K03

**Lấy điểm public thật của baseline**

### Đầu vào và phạm vi

- Gói SB-K02, contract và phiên Kaggle có quyền trên đội. Dùng preset `baseline` tường minh. Lần nộp dùng đúng mục đích và phạm vi đã được nhóm ủy quyền.
- Bàn giao `docs/experiments/SB-K03.md`, version notebook, submission ID và kết quả chấm. Báo cáo liên kết manifest và log.

### Thực hiện

1. Xác nhận đội, quota, hạn, gói code và tài nguyên đính kèm. Mở notebook private do nhóm tạo, gắn đúng asset theo contract, chọn CPU và Internet Off. Lưu version chạy toàn bộ cell. Kiểm tra log và file đầu ra theo contract. Ghi wall time quan sát được.
2. Nộp đúng notebook version vào đúng cuộc thi và đội khi có quyền. Lưu ID và thời điểm ngay khi hệ thống ghi nhận. Kiểm tra Submissions trước khi thử nộp lại nếu trình duyệt bị ngắt.
3. Theo dõi đến khi Kaggle chấm xong hoặc báo lỗi. Khi lỗi, đọc log và phân loại lỗi phụ thuộc, version, input/output, schema hoặc timeout. Sửa phần có thể sửa, chạy lại preflight rồi nộp lại nếu quyền, thời gian và quota cho phép. Nếu chờ hệ thống, giữ ID và trạng thái `IN_PROGRESS` trong hồ sơ.
4. Ghi điểm public với độ chính xác hiện có, nguồn score, tên đội, slug, ID và hash gói. Nếu baseline đã đạt đích public, chuyển SB-K06 để ghi bằng chứng và ra quyết định tiếp theo. Nếu cao hơn, tiếp tục SB-E04 và SB-K04 để thử ứng viên.

### Nghiệm thu

- [ ] Có baseline đã chấm của đúng đội, notebook version, submission ID, runtime, source hash và score đối chiếu từ trang Submissions.
- [ ] Hồ sơ kết luận `MET` hoặc `ABOVE_TARGET` theo đích public đã giao.

Khi còn thiếu quyền hoặc Kaggle chưa cho chạy, bàn giao artifact offline, trạng thái và bước tiếp tục cụ thể.

## SB-K04

**Đóng gói và nghiệm thu bản ứng viên offline**

### Đầu vào và phạm vi

- Trình đóng gói SB-K02, `submission/selection.json` và bằng chứng parity SB-P04.
- Bàn giao `artifacts/sb/<round>-release/`, `release_manifest.json`, preflight và `docs/experiments/SB-K04.md`. Dùng cùng contract đã xác nhận, cập nhật SB-K01 nếu mẫu chính thức đổi.

### Thực hiện

1. Lấy preset từ quyết định đã chốt. Đối chiếu policy hash và revision nguồn, bảng holdout, bảng 30 cặp và parity tại SB-P04. Nếu chốt preset làm thay đổi hash tệp dispatch, dùng bằng chứng tương đương tường minh/mặc định đã ghi.

```powershell
$py = '.\.venv\Scripts\python.exe'
$selection = Get-Content -Raw 'submission/selection.json' | ConvertFrom-Json
$release = "artifacts/sb/$($selection.round)-release"
& $py submission/build_release.py --preset $selection.winner_preset --output-dir $release
```

2. Giải nén bản phát hành và chạy smoke import, action và kiểm tra schema từ chính payload notebook sẽ dùng. Kiểm tra cặp nóng và lạnh ở hai layout. So action đã đóng gói với local. Xác nhận dependency đã đính kèm hoặc có sẵn từ dữ liệu/runtime đã được xác minh.
3. Ghi manifest phát hành, hash, log, ước lượng runtime và từng nguồn dữ liệu. Dùng số đo SB-K03 cho baseline và số đo local candidate để lập lịch. Giữ gói baseline sẵn để phục hồi khi phiên bản candidate lỗi.

### Nghiệm thu

- [ ] Gói tái lập được từ đúng preset, có manifest và checksum. Notebook/payload chạy offline qua fixture đã xác minh, với action parity trên hai layout.
- [ ] Hồ sơ khớp quyết định ở SB-P04, báo cáo đánh giá có đủ cặp, và có đường dẫn phiên bản baseline để phục hồi.

## SB-K05

**Nộp bản phát hành và xác nhận điểm**

### Đầu vào và phạm vi

- SB-K04, contract đang có hiệu lực, quyền nộp bản phát hành của đội và quota thật.
- Bàn giao `docs/experiments/SB-K05.md` với từng round, notebook version, submission ID, artifact và kết quả.

### Thực hiện

1. Kiểm tra lịch còn lại, ID gói định nộp và Submissions của đội. Nếu đúng gói/preset đã có một lượt chấm hợp lệ của cùng đội trong cùng đợt chấm thì xác minh và dùng lại bằng chứng. Nếu cần lượt mới, chạy notebook CPU tắt Internet từ chuẩn bị version tới đầy đủ output như SB-K03.
2. Nộp đúng version đã chạy thành công theo quyền được cấp. Theo dõi job và khắc phục lỗi có thể sửa. Sau khi nhận score, ghi đường dẫn nguồn, thời gian, fingerprint, ID và score hiển thị. Ghi thêm giá trị chính xác hơn nếu nguồn cấp và rubric cần.
3. Với đích public mặc định, so score đúng phiên bản với `0.00950`. Với đích private, ghi riêng public hiện có và chờ kết quả private đúng lần nộp. Dùng `MET`, `ABOVE_TARGET` hoặc `UNVERIFIED` theo [quy trình thực thi](THUC-THI.md). Ghi vòng cải tiến tiếp khi chưa đạt.

### Nghiệm thu

- [ ] Có lượt chấm hợp lệ cho đúng payload. Có thể tái tạo liên kết từ commit/preset đến notebook version và submission ID.
- [ ] Tình trạng đích điểm có nguồn, độ chính xác và đúng bảng. Lượt chấm thành công khép lại mã dù điểm đang ở trên mốc.

## SB-K06

**Chốt lựa chọn cuối và bàn giao kết quả**

### Đầu vào và phạm vi

- Các lần nộp hợp lệ ở SB-K03 hoặc SB-K05, báo cáo local tương ứng và rubric đích điểm.
- Bàn giao `docs/experiments/SB-K06.md` và bảng chọn trong `submission/final_selection.json`. Áp dụng lựa chọn trên Kaggle khi người dùng đã ủy quyền và trang thi đang cho phép. Đường ngắn qua SB-K03 dùng khi baseline đã đáp ứng đích public được giao.

### Thực hiện

1. Lập bảng những bản đủ điều kiện. Mỗi hàng có commit, preset, hash gói, notebook version, submission ID, trạng thái chấm, public score, private score nếu đã có, tập holdout, cặp và số bước. Dùng cùng tập và cùng simulator khi so điểm local. Dùng đúng nguồn scoreboard khi xác nhận đích.
2. Nếu đích là public, ghi bản có public score thấp nhất đã xác minh và ưu tiên bản đạt mốc. Khi cần chọn bản cuối cho private, lấy bản có điểm holdout phù hợp nhất trên cùng tập kiểm tra độc lập, dùng worst case thấp hơn khi hòa. Nếu trang thi cho chọn thêm một bản, dùng ứng viên dự phòng đủ điều kiện đã có bằng chứng. Ghi lý do chọn từng ID và quota quan sát được.
3. Lưu `competition_slug`, `round`, `target_leaderboard`, `target_score`, `target_status`, `entries`, `selected_submission_ids`, `selection_verified_at_utc` và `sources`. Ghi rõ lựa chọn đề xuất và lựa chọn đã được xác nhận trên Kaggle. Khi quyền đã cấp và hệ thống cho chọn bản cuối, đối chiếu việc chọn chính xác trên giao diện rồi cập nhật mốc giờ.
4. Ghi kết luận một dòng kèm bằng chứng nguồn, cách tái lập từ archive và người giữ bản dự phòng. Khi kết quả private chưa công bố, ghi `UNVERIFIED` và thời điểm phát hành do Kaggle hiển thị nếu có.

### Nghiệm thu

- [ ] Hồ sơ có bảng điểm theo đúng phiên bản, ID bản chính/dự phòng theo quota và đường dẫn đầy đủ để kiểm chứng lại.
- [ ] Với phạm vi chốt trên Kaggle, có bằng chứng các ID đã chọn hoặc blocker quyền/thời hạn được ghi chính xác. Với phạm vi bàn giao, file quyết định đủ cho tài khoản có quyền thực thi.
- [ ] Mốc `0.00950` chỉ mang trạng thái `MET` khi điểm đúng bảng và đúng tiêu chí đã được đối chiếu.

