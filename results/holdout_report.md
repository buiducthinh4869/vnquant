# Holdout 01/2023–11/2026 (30/12/2026)

Mở một lần. Cấu hình: results/final_config.json (ghi 2026-12-30T15:08:29+07:00). Kết quả ghi nguyên.

| tầm | rank IC | t IC | kỳ | Q5−Q1 | t Q5−Q1 | p đơn điệu | dốc hiệu chỉnh | vượt/năm sau phí | Sharpe | sụt giảm lớn nhất | DSR |
|---|---|---|---|---|---|---|---|---|---|---|---|
| week | 0.0357 | 4.15 | 201 | 0.0039 | 4.17 | 0.048 | 0.67 | -0.019 | -0.03 | -0.497 | 0.07 |
| month | 0.0184 | 1.85 | 46 | 0.0035 | 1.00 | 0.350 | 0.21 | -0.100 | -0.55 | -0.475 | 0.03 |
| quarter | 0.0356 | 4.65 | 44 | 0.0048 | 0.95 | 0.372 | 0.14 | -0.148 | -0.93 | -0.543 | 0.00 |
| year | -0.0007 | -0.04 | 34 | -0.0411 | -2.15 | 0.975 | -0.05 | -0.174 | -1.03 | -0.609 | 0.00 |


## H1 (PREREG_v5 mục 1): bỏ ILLIQ, SIZE, BETA khỏi fm-0.9

IC theo kỳ của hai cấu hình trên holdout, khác biệt ghép cặp theo ngày lập, t Newey–West (số trễ như tầm), một phía, mức 5%.

| tầm | IC hiện tại | IC bỏ ba nhóm | chênh | t NW | kỳ | p một phía | kết luận |
|---|---|---|---|---|---|---|---|
| month | 0.0184 | 0.0594 | 0.041 | 5.01 | 46 | 0 | ủng hộ H1 |
| quarter | 0.0356 | 0.1044 | 0.0688 | 6.61 | 44 | 0 | ủng hộ H1 |


## Phân rã sai số danh mục, tầm tháng (trung bình mỗi tháng)

thực tế − dự báo = hằng số + Σ đặc trưng (λ thực − λ dùng)·z̄ + sự kiện + riêng lẻ; chi phí tính riêng.

| thành phần | trung bình |
|---|---|
| realized | -0.0024 |
| forecast | 0.0171 |
| const | -0.0041 |
| MOM | 0.0001 |
| REV | -0.003 |
| ILLIQ | 0.0025 |
| SIZE | -0.0077 |
| BETA | -0.0003 |
| MAX | 0.0024 |
| LIMIT | 0.0008 |
| FFLOW | -0.0007 |
| ROOM | -0.0001 |
| ROOMFULL | 0.0002 |
| PROP | -0.0028 |
| BM | -0.0019 |
| EP | 0.0024 |
| ROE | -0.0033 |
| INV | -0.0015 |
| ACC | -0.0008 |
| event | 0.0009 |
| idio | -0.0025 |
| cost | -0.0022 |


Kiểm tra cộng dồn: sai lệch lớn nhất 5.55e-17.

## Đề xuất điều chỉnh

| triệu chứng | bằng chứng | đề xuất |
|---|---|---|
| Dốc hiệu chỉnh < 1 (dự báo quá tự tin) | dốc 0.21 | Giảm w (dựa ít hơn vào ước lượng gần), t |
| λ thực của SIZE ngược dấu kỳ vọng 12 kỳ  | trung bình 0.0231, t 2.38, 12 kỳ | Xét λ¹ (tương tác với trạng thái thị trư |
| λ thực của ROE ngược dấu kỳ vọng 12 kỳ g | trung bình -0.0243, t -2.51, 12 kỳ | Xét λ¹ (tương tác với trạng thái thị trư |
| λ thực của INV ngược dấu kỳ vọng 12 kỳ g | trung bình 0.0194, t 4.38, 12 kỳ | Xét λ¹ (tương tác với trạng thái thị trư |


Đây là đề xuất. Cấu hình chỉ đổi sau khi Thịnh đồng ý; mọi thay đổi ghi vào experiments.jsonl.

