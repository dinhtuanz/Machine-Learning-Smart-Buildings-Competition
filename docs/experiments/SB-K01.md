# SB-K01 · Thể lệ, đội và contract Kaggle

| Mục | Giá trị |
| --- | --- |
| Trạng thái mã | `DONE` |
| Người thực hiện | Codex, vai trò tích hợp của thành viên 3 |
| Round | `r01` |
| Ngày kiểm tra | 30/11/2026, 13:40–13:46 giờ Việt Nam (06:40–06:46 UTC) |
| Git HEAD đầu vào | `6aed79e30899d0874cd30e5bdee451b13fd4cb8a` trên `work/ngay-1` |
| Contract bàn giao | [submission/kaggle_contract.json](../../submission/kaggle_contract.json) |

## Thể lệ và trạng thái đội

- Tab Team trong phiên đã đăng nhập `studentdoeskaggle` hiển thị đúng ba thành viên của đội `INT3405E1_TTQ` là `trungphmasd`, `dinhtuanz` và `studentdoeskaggle`. Cả ba đã xuất hiện trong danh sách thành viên. Đội đã đủ người theo kế hoạch. [Kaggle Team](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/team)
- Rules và API cấu hình đều xác nhận tối đa **5 thành viên**, **5 lượt nộp mỗi ngày của đội** và **2 bản chấm cuối**. Tab Submissions hiển thị `0/2` bản được chọn lúc kiểm tra và cho biết Kaggle tự điền các suất còn trống từ những bản đủ điều kiện có điểm tốt nhất. [Kaggle Rules](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/rules) · [Kaggle Submissions](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/submissions) · [Phản hồi API đã lưu](../../results/sb/r01-kaggle-contract/kaggle-public.json)
- Điểm xuất phát cho SB-K02 là notebook **CPU**, **Internet Off**, giới hạn **540 phút**. Code Requirements xác nhận giới hạn CPU và yêu cầu tắt Internet. Asset cuộc thi liệt kê GPU là accelerator bị hạn chế. Metadata của lần chạy mẫu lịch sử có Internet bật, vì vậy SB-K02 cần đặt cấu hình tắt Internet tường minh khi tạo notebook của đội. [Code Requirements](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/overview/code-requirements) · [Metadata asset và notebook](../../results/sb/r01-kaggle-contract/kaggle-public.json)

| Mốc | UTC | Giờ Việt Nam | Bằng chứng |
| --- | --- | --- | --- |
| Vào cuộc thi | 03/12/2026 23:59:59 | **04/12/2026 06:59:59** | `prohibitNewEntrantsExplicitDeadline` |
| Gộp đội | 03/12/2026 23:59:59 | **04/12/2026 06:59:59** | `teamMergerExplicitDeadline` |
| Nộp cuối | 15/01/2027 17:59:59 | **16/01/2027 00:59:59** | `deadline` và giờ `Close` trên trang thi |
| Mốc lập lịch chọn bản cuối | Trước 15/01/2027 17:59:59 | Trước **16/01/2027 00:59:59** | Giờ `Close`. Rules và Submissions công bố cách chọn và số suất. Chưa thấy timestamp chọn bản cuối riêng. |

API đọc lúc `2026-11-30T06:40:45Z` khớp bản chụp ngày 29/11. Phần mô tả Timeline vẫn ghi 03/01/2027 cho vào và gộp đội, cùng 15/01/2027 cho nộp cuối, theo giờ mặc định 23:59 UTC. Để lập lịch, dùng các mốc sớm hơn từ cấu hình đang chạy. Riêng hạn nộp, giờ `Close` trên giao diện khớp API đến giây. Lấy giờ đóng làm mốc chọn bản cuối và kiểm tra lại mục Submissions khi thực hiện SB-K06. [Kaggle Timeline](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/overview/timeline) · [API đang chạy](../../results/sb/r01-kaggle-contract/kaggle-public.json) · [Bản chụp 29/11](../../results/public-leaderboard-2026-11-29T054444Z.json)

## Tài nguyên và giao diện chấm

- Tab Data giới thiệu **TransferPolicy Notebook** của **Ayush Rai** (`ayushrai1114`). Mã tải từ bản công bố v1, version ID `219365060`, run ID `358058240`. SHA-256 của notebook tải về được ghi trong contract. Hồ sơ ở nhánh pilot `2383152` giúp tìm URL. Giao diện dưới đây được đối chiếu lại với mã của bản công bố. [Kaggle Data](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/data) · [Notebook mẫu](https://www.kaggle.com/code/ayushrai1114/transferpolicy-notebook?scriptVersionId=358058240) · [Nguồn notebook](https://www.kaggle.com/kernels/scriptcontent/358058240/download)
- Gắn input **Smart Buildings Competition** của University of Washington, competition ID `157303`. API trả bundle công khai hiện hành **v9**, ID `23594193`, khớp metadata input hiển thị cho notebook mẫu tại lúc đọc. Version notes ghi `Data prep @ 281a8f68ba8df5f7521cb906bd1f39efd893dce4`. Đường dẫn mẫu là `/kaggle/input/competitions/neurips-2026-smart-buildings/`. Data Explorer hiển thị `kaggle_evaluation/smart_buildings_inference_server.py` và `kaggle_evaluation/gateway.py`. [Kaggle Data Explorer](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/data?select=kaggle_evaluation) · [Đối chiếu bundle](../../results/sb/r01-kaggle-contract/kaggle-public.json)
- Notebook khai báo lớp kế thừa `kaggle_evaluation.smart_buildings_inference_server.Policy`, có `__init__(building_meta_data, action_spec)` và `get_action(obs)`, rồi gọi `SmartBuildingsInferenceServer(TransferPolicy).run(competition_data_folder=str(data_root))`. Harness khởi tạo policy mới cho mỗi kịch bản. Policy đọc một vector NumPy phẳng ở mỗi bước, dùng metadata và action spec theo layout, rồi trả dict gồm `continuous_action` kiểu `float32` và `discrete_action` kiểu `int32`. Với `K` AHU và `V` vùng, chiều dài lần lượt là `3K + 2 + 2V` và `K + 1`. Giá trị continuous chuẩn hóa trong `[-1, 1]` và discrete nhận `0` hoặc `1`. Dùng `low`, `high`, `shape` từ action spec và chỉ số từ metadata. [Notebook v1](https://www.kaggle.com/code/ayushrai1114/transferpolicy-notebook?scriptVersionId=358058240) · [Giao diện của ban tổ chức](https://smart-buildings-2026.github.io/competition/competition.html)

## Đầu ra và nghiệm thu

Gateway ghi `/kaggle/working/submission.parquet`. Notebook cung cấp policy và chạy inference server. Gateway chạy một kịch bản công khai khi thử mẫu và chạy các kịch bản giữ kín khi chấm. Phần đầu `gateway.py` trong Data Explorer xác nhận một dòng cho mỗi kịch bản với reward trung bình theo bước. Evaluation công bố 30 kịch bản chấm, mỗi kịch bản 8.640 bước, nên dự kiến 30 dòng khi chấm đủ bộ. [Kaggle Evaluation](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/overview/evaluation) · [Kaggle Data Explorer](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/data?select=kaggle_evaluation) · [Đường dẫn output Kaggle Notebook](https://www.kaggle.com/docs/notebooks)

Đã tải Parquet từ Output của lần chạy mẫu `358058240`. File dài 946 byte, có một dòng `building_train_1/atlanta_2` và đúng hai cột theo thứ tự `row_id`, `reward`. PyArrow 26.0.1 đọc `row_id` là `large_string` (Parquet `BYTE_ARRAY`) và `reward` là `float32` (Parquet `FLOAT`). Đã đọc lại file trong tiến trình Python riêng và đối chiếu thứ tự cột, dtype, số dòng, giá trị và SHA-256. Đây là file mẫu của lần chạy công bố. Phiên bản input của lần chạy lịch sử chưa được xác nhận từ metadata input hiện hành. [Kaggle Output](https://www.kaggle.com/code/ayushrai1114/transferpolicy-notebook/output?scriptVersionId=358058240) · [File đã tải](../../results/sb/r01-kaggle-contract/official-example-submission.parquet) · [Schema đã đọc](../../results/sb/r01-kaggle-contract/parquet-schema.json)

| Tiêu chí | Kết quả | Bằng chứng |
| --- | --- | --- |
| Có nguồn, thời điểm và trạng thái đội cho các mốc, quota và cấu hình CPU/Internet | Đạt. Đã xác nhận ba thành viên và đối chiếu Rules, Submissions, Timeline với API. | [Kaggle Team](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/team) · [Kaggle Rules](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/rules) · [Cấu hình đã lưu](../../results/sb/r01-kaggle-contract/kaggle-public.json) |
| Contract đủ tài nguyên, version, interface và schema để viết notebook | Đạt. Có bản mẫu v1, input hiện hành v9, signature của policy và schema Parquet lấy từ output chính thức. | [Contract](../../submission/kaggle_contract.json) · [Schema Parquet](../../results/sb/r01-kaggle-contract/parquet-schema.json) |

## Trường chưa quan sát được

| Trường | Lý do và nơi kiểm tra |
| --- | --- |
| `deadlines.final_selection.separate_deadline` | API, Rules và Submissions chưa hiển thị mốc chọn riêng. Dùng giờ đóng theo bảng để lập lịch và đối chiếu lại Submissions ở SB-K06. |
| `assets[].private_gateway_version` | API công khai trả gateway kernel ID `133078779`. Yêu cầu đọc metadata của kernel đó trả `403`. Phiên bản input công khai đã được ghim ở v9. |
| `policy_interface.observation.dtype` | Tài liệu và notebook mẫu khai báo `np.ndarray`. SB-K02 có thể quan sát dtype tại entry point của mẫu công khai nếu adapter cần ép kiểu. |
| `submission_output.schema.row_order` | File mẫu có một dòng. Bộ kịch bản kín và thứ tự dòng do gateway quản lý. Preflight của notebook dùng khóa `row_id` và thứ tự cột đã xác nhận. |

## Tái kiểm tra và bàn giao

Mở Team và Submissions trong phiên có quyền của đội. Các request chỉ đọc, thời điểm, ID tài nguyên và phản hồi công khai chọn lọc có trong `kaggle-public.json`. Dùng CPython 3.12 của repo để kiểm tra JSON và PyArrow 26.0.1 để đọc mẫu. PyArrow được dùng từ wheel đã kiểm tra SHA-256 trong thư mục tạm, không thêm vào dependency của repo. [Kaggle Team](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/team) · [Kaggle Submissions](https://www.kaggle.com/competitions/neurips-2026-smart-buildings/submissions) · [Bằng chứng API](../../results/sb/r01-kaggle-contract/kaggle-public.json) · [Log kiểm tra contract](../../results/sb/r01-kaggle-contract/contract-validation.log)

SB-K02 có thể bắt đầu với preset `baseline` và bằng chứng parity của SB-P01. Khi chuẩn bị pilot, kiểm tra lại version ID input và dùng mã do nhóm sở hữu cùng starter kit đã ghim. Lượt kiểm tra này chỉ đọc trang và tải mẫu công khai. [SB-P01](SB-P01.md) · [SB-K02](../trien-khai/KAGGLE.md#sb-k02) · [Starter kit](https://github.com/smart-buildings-2026/starter-kit/tree/1fb75606d12e016463fbc63de704967c5b2bf9d5)
