# Mẫu ghi thí nghiệm

Copy file này thành `docs/experiments/YYYY-MM-DD-ten-thi-nghiem.md` khi bắt đầu một run.

| Trường | Giá trị |
| --- | --- |
| Người thực hiện / ngày | |
| Git commit trước khi chạy | |
| Policy / tham số / seed | |
| Python / dependency lock / phần cứng | |
| Building / weather / scenario | |
| Số bước mỗi episode | |
| Nguồn dữ liệu / phiên bản model | |
| Thư mục kết quả hoặc link tài nguyên riêng tư | |

## Giả thuyết

Thay đổi gì, dự kiến cải thiện ở điều kiện nào?

## Lệnh tái lập

```powershell
# Dán lệnh thực tế đã dùng.
```

## Kết quả

| Policy / commit | Scenario hoặc tập đánh giá | Bước | Metric | Thời gian |
| --- | --- | --- | --- | --- |
| Baseline | | | | |
| Candidate | | | | |

Ghi metric đúng tên, chiều tốt hơn và cùng horizon. Ghi cả scenario xấu nhất;
không chỉ báo cáo trung bình. Run ngắn chỉ dùng để debug, không so với baseline 8640 bước.

## Kết luận / bước tiếp theo

Giữ hay loại thay đổi? Có vấn đề comfort, action bounds, thời gian hoặc bộ nhớ không?

## Submission (nếu có)

Notebook URL/version, dataset/model version, thời điểm, commit, validation score,
leaderboard score và người phụ trách nộp.
