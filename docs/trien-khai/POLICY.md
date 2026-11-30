# Phiếu công việc của thành viên 1

Chạy theo chiều SB-P01 → SB-P02 → SB-P03. SB-P04 chốt preset sau đánh giá. SB-P05 dùng cho vòng tiếp theo khi có bằng chứng cần cải tiến. Mỗi mã lưu hồ sơ theo [quy trình thực thi](THUC-THI.md).

## Giao diện dùng chung

Policy công khai cho dự án là `TransferPolicy(building_meta_data, action_spec, *, preset=None)` và `get_action(obs)`. `preset=None` lấy preset mặc định của bản phát hành. Một tên preset cụ thể chọn đúng cấu hình đó và tên sai trả lỗi rõ ràng. `python -m smart_buildings.evaluate --policies transfer` là đường chạy kiểm tra preset mặc định. Runner SB-E02 truyền preset tường minh cho đối chứng.

Giao diện trả `continuous_action` kiểu `np.float32` trong `[-1, 1]` và `discrete_action` kiểu `np.int32` với giá trị `0` hoặc `1`. Dùng đúng shape từ `action_spec`. Với `K` AHU và `V` vùng theo cấu trúc chuẩn, shape lần lượt là `(3K+2+2V,)` và `(K+1,)`. Đọc observation fields, chỉ số actuator, cách chuẩn hóa và map vùng–AHU từ metadata khi khởi tạo. Xác nhận đơn vị của từng field trước khi tính bằng Kelvin hoặc Pa. [Template và layout action](../../smart_buildings/baselines/transfer_policy.py) · [Giao diện chính thức](https://smart-buildings-2026.github.io/competition/competition.html)

State của PID, áp quạt và các bộ đếm thuộc từng instance. Tạo mới ở mỗi episode hoặc đặt lại toàn bộ state bằng `reset()` nếu entry point có dùng. Điều khiển dựa trên trạng thái đã thấy và metadata được cấp. Hành vi mặc định khi tín hiệu lịch hoặc tín hiệu reset áp tùy chọn thiếu được nêu trong từng phiếu.

## SB-P01

**Đưa baseline của ban tổ chức vào entry point của nhóm**

### Đầu vào và phạm vi

- [Template `TransferPolicy`](../../smart_buildings/baselines/transfer_policy.py), [`PIDWaterResetPolicy`](../../smart_buildings/baselines/pid_plus.py) và [`POLICY_MAP`](../../smart_buildings/evaluate.py).
- Dùng `smart_buildings/baselines/transfer_policy.py` và thêm `smart_buildings/baselines/transfer_policy_test.py` để xác nhận parity và contract. Hồ sơ tại `docs/experiments/SB-P01.md`.
- Baseline là phiên bản của starter kit với `RESET_FULL_K = 4.0`. Ghi nguồn, commit và thông số gốc. Nhánh `feat/water-reset-policy` cung cấp bằng chứng tham khảo cho biến thể `2.0`.

### Thực hiện

1. Thay template bằng adapter hoặc lớp kế thừa `PIDWaterResetPolicy`. Tên evaluator vẫn là `transfer`. Thêm preset `baseline` và chọn nó khi gọi constructor mặc định.
2. Dùng chung code baseline để đảm bảo math, lệnh thiết bị và state parity. Tạo hai instance riêng để so action trên từng observation giống nhau. Đối chiếu nhiều bước để kiểm tra cả tích phân và chuyển trạng thái.
3. Viết kiểm thử trên hai layout trong `smoke`. Bao phủ dữ liệu có nhu cầu sưởi, làm lạnh, ở trong dải và case reset episode. Kiểm tra dtype, shape, cận và giá trị hữu hạn. Chạy các test simulator đã có khi thay đổi tác động vào đường chạy chung.
4. Chạy CLI trên cả hai layout với `--policies pid_water transfer`, cùng số bước và config. Ghi kết quả test, action parity và đường dẫn summary trong hồ sơ.

```powershell
$py = '.\.venv\Scripts\python.exe'
$env:MPLBACKEND = 'Agg'
& $py -m unittest smart_buildings.baselines.transfer_policy_test
& $py -m smart_buildings.evaluate --policies pid_water transfer --buildings building_train_1 --weathers fairbanks_1 --steps 2 --results-dir results/sb/r01-policy-base
& $py -m smart_buildings.evaluate --policies pid_water transfer --buildings building_train_8 --weathers phoenix_4 --steps 2 --results-dir results/sb/r01-policy-base
```

### Nghiệm thu

- [ ] Tên `transfer` chạy qua CLI gốc, mặc định và `preset="baseline"` cho cùng action, cùng state khi khởi tạo lại.
- [ ] So với `pid_water` gốc trên hai layout cho action khớp từng phần tử trên chuỗi observation cùng đầu vào. Cả hai lượt CLI hoàn tất số bước dự kiến.
- [ ] `transfer_policy_test` đạt. Hồ sơ chỉ ra commit/code dùng lại, thông số baseline, lệnh cần để tái lập và bốn summary của CLI.

## SB-P02

**Thử điều hòa sớm theo lịch được cấp**

### Đầu vào và phạm vi

- Policy và bằng chứng SB-P01. Xem cách `comfort_mode_now` và `comfort_mode_soon` được thêm vào vector. `soon` là trạng thái comfort mode vào thời điểm sau 60 phút trong simulator hiện tại. [Environment](../../smart_buildings/smart_control/environment/environment.py)
- Thêm preset `precondition` trong `transfer_policy.py` và kiểm thử tương ứng. Nếu cần một điểm mở rộng để chọn lịch ở cả hai vòng điều khiển, có thể trích hàm chung trong `pid_plus.py` và chứng minh hành vi mặc định của baseline giữ parity.
- Bàn giao code và `docs/experiments/SB-P02.md`. SB-E03 chịu trách nhiệm đo tác động về điểm.

### Thực hiện

1. Cache index của cờ lịch. Với `now=0` và `soon=1`, lấy `comfort_temp_window` để điều khiển sớm. Với `now=1`, dùng dải comfort. Với cả hai cờ bằng 0, dùng `eco_temp_window`. Nếu cờ cần thiết thiếu hoặc không hợp lệ, dùng lựa chọn dải của baseline cho bước đó.
2. Dùng cùng dải hữu hiệu trong quyết định AHU, damper, reheat và water reset. Chỉ kích hoạt thiết bị khi logic sai số của controller cho biết cần điều hòa. Dùng biên bù ban đầu `0.0 K`. Kiểm tra mép dải và thứ tự giới hạn nếu thêm biên bù trong vòng sau.
3. Kiểm chứng cửa sổ điều hòa sớm bằng observation mô phỏng với bốn tổ hợp cờ và tình huống tín hiệu thiếu. Với cùng độ lệch nhiệt ngoài dải comfort nhưng còn trong dải eco, action cần phản ánh thay đổi khi `soon` lên 1. Đo cả chiều sưởi và làm lạnh.
4. Chạy regression của SB-P01 và một rollout ngắn có thời điểm chuyển lịch để xem trace. Nếu CLI truyền preset qua runner chưa sẵn, dùng fixture với constructor `preset="precondition"` và simulator hiện có. Ghi điều kiện kích hoạt đã quan sát, dải và action trước/sau.

### Nghiệm thu

- [ ] Preset `precondition` tái lập được từ tên preset. Lịch và các vùng ngoài dải tạo hành vi đúng trên cả hai layout.
- [ ] Lệnh cho nước, AHU và VAV dùng cùng dải của bước theo thiết kế. Có test cho tín hiệu tùy chọn bị thiếu hoặc sai.
- [ ] Parity `baseline` của SB-P01 vẫn đạt. Hồ sơ có kết quả test và một trace chuyển lịch.

## SB-P03

**Đặt áp quạt theo nhu cầu vùng**

### Đầu vào và phạm vi

- SB-P02 và các map áp suất, damper, AHU–vùng. Tách áp quạt của từng AHU khỏi áp bơm HWS bằng map của controller. [PIDPolicy](../../smart_buildings/baselines/pid.py) · [Cách tạo metadata](../../smart_buildings/evaluate.py)
- Thêm preset `fan_reset` và `precondition_fan` trong policy nhóm, cập nhật `transfer_policy_test.py`. Có thể bổ sung điểm mở rộng cho áp quạt và recirculation trong `pid_plus.py` nếu cần và chứng minh parity của baseline. Hồ sơ tại `docs/experiments/SB-P03.md`.

### Thực hiện

1. Với mỗi AHU đang chạy, đặt áp suất ban đầu ở sàn vận hành. Dùng `200 Pa` từ starter kit khi phù hợp với config, giới hạn thêm bởi dải native lấy qua metadata của action áp quạt. Dùng giới hạn trong metadata và fallback của baseline khi thiếu dữ liệu cần thiết. AHU tắt được đặt lại bộ đếm và trạng thái áp quạt cho lần bật kế tiếp.
2. Tính độ lệch của mỗi vùng so với dải đang dùng bằng nhiệt độ đã đổi về Kelvin. Đổi damper command liên tục sang tỷ lệ mở thực theo chuẩn hóa action. Một bước có yêu cầu tăng áp khi ít nhất một vùng có damper từ `90%` và độ lệch lớn hơn `0.20 K`. Sau `3` bước yêu cầu liên tiếp, tăng `100 Pa`. Một bước có thể giảm áp khi tất cả vùng có damper tối đa `55%` hoặc tất cả sai số nhỏ hơn `0.10 K`. Sau `6` bước đủ điều kiện liên tiếp, giảm `50 Pa`. Khi đủ điều kiện cả hai, xử lý yêu cầu tăng trước. Đặt lại bộ đếm tương ứng sau khi đổi áp và chặn áp ở dải hợp lệ.
3. Với vùng hợp lệ lệch từ `2 K`, dùng ít nhất mức áp baseline cho bước đó như đường phục hồi. Dùng action áp baseline khi thiếu mapping hoặc không có vùng hợp lệ ở AHU đó. Đo các trường hợp một AHU tắt, khởi động lại và nhiều AHU có nhu cầu trái chiều.
4. Dùng áp suất thực sự được chọn để tính ngưỡng chi phí trong nhánh economizer. Chuyển về vector action bằng metadata của đúng trường. Các quyết định bật thiết bị, cấp nhiệt độ và van đi qua controller của preset gốc tương ứng.
5. `fan_reset` kết hợp lịch baseline với luật áp quạt. `precondition_fan` kết hợp lịch điều hòa sớm với cùng luật áp quạt. Xuất danh sách preset và tham số mặc định cho SB-E03.

### Nghiệm thu

- [ ] Hai preset mới có test chuỗi đủ bước tăng, giảm, duy trì, phục hồi khi lệch lớn và reset khi AHU tắt. Có test giới hạn và dấu vân tay action của áp bơm HWS khi chỉ bật fan reset.
- [ ] Telemetry kiểm thử chứng minh economizer nhận áp quạt đã chọn. Kiểm tra ít nhất hai layout và hai AHU trong một chuỗi.
- [ ] Regression baseline và `precondition` đạt. Có lệnh hoặc fixture tái lập smoke cho cả bốn preset `baseline`, `precondition`, `fan_reset`, `precondition_fan`.

## SB-P04

**Chốt preset mặc định của bản phát hành**

### Đầu vào và phạm vi

- `selection.json` và hồ sơ hoàn chỉnh của [SB-E04](DANH-GIA.md#sb-e04), hoặc [SB-E05](DANH-GIA.md#sb-e05) nếu chốt vòng tiếp theo. Dùng vòng đã được chọn trong yêu cầu hoặc vòng quyết định hợp lệ gần nhất.
- `transfer_policy.py` hoặc tệp cấu hình mặc định đã dùng trong policy, cùng test parity. Copy quyết định đã xác nhận vào `submission/selection.json` cùng `docs/experiments/SB-P04.md`.

### Thực hiện

1. Kiểm tra preset, cấu hình, commit hoặc hash nội dung, simulator và artifact trong file quyết định. Nếu source tính action đã thay đổi từ lần đo, đối chiếu diff và chạy lại phần đánh giá bị ảnh hưởng trước khi chốt.
2. Đặt preset mặc định chính xác theo quyết định. Chạy constructor mặc định và constructor với preset tường minh trên cùng chuỗi observation, so sánh từng action. Giữ `baseline` gọi được tường minh để đóng gói pilot hoặc phục hồi.
3. Chạy smoke CLI trên hai layout và cập nhật hồ sơ. Ghi commit/hash trước và sau chốt, cấu hình hiệu lực, hash quyết định và lệnh tái lập.

### Nghiệm thu

- [ ] Preset mặc định tương đương preset được chọn trên các trường hợp đã kiểm thử. Dispatcher trả đúng cấu hình và mọi kiểm thử policy đạt.
- [ ] `submission/selection.json` truy được đến run và kết quả đầy đủ. `transfer` qua CLI dùng bản đã chốt, có bằng chứng smoke hai layout.

## SB-P05

**Tạo ứng viên vòng sau theo nguyên nhân đã đo**

### Đầu vào và phạm vi

- Dùng sau SB-E04 khi còn cần cải tiến, chẳng hạn SB-K05 trả `ABOVE_TARGET` hoặc đánh giá cho thấy preset mới chưa vượt baseline. Nếu đích được giao đã đạt, ghi `SKIPPED` và liên kết bằng chứng.
- Dùng bảng thành phần trên `dev`, kết luận các lần đánh giá trước và preset tốt nhất đã chốt. Chỉ chỉnh nhóm tham số liên quan nguyên nhân chính. Tạo một hoặc hai preset mới có tên mô tả, fixture tương ứng và `docs/experiments/SB-P05.md`.

### Thực hiện

1. Đo `comfort_loss` và `energy_loss + carbon_loss` cho ca khó trong `dev`. Xem đoạn trước và sau lúc có người, nhiệt độ từng vùng, fan run, áp quạt và reheat khi cần để xác định nguyên nhân.
2. Nếu phạt tiện nghi là thành phần chính, bắt đầu với biên bù vào trong dải comfort `0.20 K` và `0.40 K` khi lịch comfort hoặc điều hòa sớm đang hoạt động. Kiểm tra bề rộng dải trước khi áp dụng và ưu tiên biên nhỏ hơn khi kết quả ngang nhau. Nếu năng lượng và carbon là phần chính, thử giảm mức tăng áp về `75 Pa` hoặc rút thời gian giảm áp về `4` bước, từng thay đổi một. Khi preset đang dẫn đầu chưa bật chức năng cần chỉnh, lấy preset có chức năng đó và điểm `dev` tốt nhất làm gốc cho biến thể, đồng thời dùng preset đang dẫn đầu làm đối chứng.
3. Nếu log ca lạnh chỉ ra thiếu nhiệt do nước với damper và quạt đã có lưu lượng, có thể thử thêm `RESET_FULL_K=3.0` thay cho một trong hai ứng viên trên. So kèm ca nóng để phát hiện chi phí ngoài giả thuyết.
4. Dùng `screen` và kết quả `dev` cùng điều kiện để chọn ứng viên cho SB-E05. Lưu config, nguồn phần code viết mới, smoke, lệnh chạy và lựa chọn. Khóa các tham số trước khi xem tập sinh mới.

### Nghiệm thu

- [ ] Có giả thuyết gắn với số liệu `dev` và ít nhất một ứng viên được kiểm thử đúng contract, hoặc bằng chứng hợp lệ để ghi `SKIPPED`.
- [ ] Có bảng đối chứng trên `screen` và một lựa chọn đưa sang SB-E05. Cấu hình và hash nguồn đủ để chạy lại.

