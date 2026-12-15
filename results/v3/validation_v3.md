# Kiểm định v3: struct-1.0 so với fm-0.9 (2020–2022)

Sinh bởi `python -m vnq model bayes`. Đoạn 2020–2022 là đoạn kiểm định; holdout 2023–2026 chưa mở.
Trước 2022 mẫu có thiên lệch sống sót (docs/survivorship.md). Mọi số dưới đây đều chịu thiên lệch này.

## So sánh theo tầm

IC: rank IC trung bình theo kỳ, t Newey–West (trễ 4/4/6/12). Q5−Q1 sau phí: chênh lệch lợi suất vượt thị trường trung bình nhóm cao nhất trừ nhóm thấp nhất mỗi kỳ, trừ phí 0,4% một vòng mua bán nhân tỷ lệ mã mới so với kỳ trước cùng chuỗi, tính theo đơn vị của tầm. Dốc gộp: hệ số hồi quy của thực tế lên dự báo trên mọi dòng, gồm cả biến động theo thời gian của mức chung. Dốc trong kỳ: cùng hồi quy sau khi trừ trung bình theo ngày lập (chỉ so các mã với nhau); P(dốc trong kỳ > 0) từ chuỗi dốc theo kỳ, t Newey–West. Dự báo: 0.9 dùng mu_cal, 1.0 dùng trung bình hậu nghiệm. Phủ 80%: tỷ lệ thực tế nằm trong khoảng 80%; mục tiêu 0,80, cả hai mô hình đều thấp hơn mục tiêu (khoảng hẹp hơn mức cần).

| Tầm | Mô hình | IC | t | Q5−Q1 sau phí | t | Dốc gộp | Dốc trong kỳ | P(dốc trong kỳ > 0) | Phủ 80% | Brier | Số kỳ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| week | struct-1.0 | 0.0091 | 0.74 | -0.0022 | -0.85 | -0.208 | 0.365 | 0.798 | 0.732 | 0.2492 | 155 |
| week | fm-0.9 | 0.0224 | 2.15 | -0.0003 | -0.13 | 0.366 | 0.580 | 0.963 | 0.738 | 0.2490 | 155 |
| month | struct-1.0 | -0.0057 | -0.22 | 0.0105 | 0.74 | -0.495 | 1.083 | 0.653 | 0.717 | 0.2524 | 35 |
| month | fm-0.9 | 0.0515 | 2.13 | 0.0019 | 0.12 | 0.049 | 0.339 | 0.137 | 0.721 | 0.2514 | 35 |
| quarter | struct-1.0 | -0.0308 | -0.74 | 0.0109 | 0.27 | -0.540 | 0.268 | 0.740 | 0.751 | 0.2563 | 33 |
| quarter | fm-0.9 | 0.0491 | 1.27 | 0.0507 | 1.80 | 0.165 | 0.301 | 0.983 | 0.739 | 0.2536 | 33 |
| year | struct-1.0 | -0.0151 | -0.59 | -0.0174 | -0.36 | -2.984 | 0.025 | 0.278 | 0.729 | 0.2867 | 23 |
| year | fm-0.9 | 0.0796 | 7.55 | 0.1777 | 3.38 | -0.024 | 1.169 | 0.999 | 0.723 | 0.2799 | 23 |

### Tầm v1.0 thua

- week: v1.0 thua ở IC, Q5−Q1 sau phí, phủ 80% xa 0,80 hơn, dốc trong kỳ xa 1 hơn.
- month: v1.0 thua ở IC, phủ 80% xa 0,80 hơn.
- quarter: v1.0 thua ở IC, Q5−Q1 sau phí, dốc trong kỳ xa 1 hơn.
- year: v1.0 thua ở IC, Q5−Q1 sau phí, dốc trong kỳ xa 1 hơn.

## Hệ số hậu nghiệm bản v1.0 (prior đến 2022, chưa có kỳ trực tiếp đến hạn)

| Tầm | κ (TB) | κ (sd) | P(κ > 0) | β (TB) | β (sd) | P(β > 0) | Q chéo (κ, β) |
|---|---|---|---|---|---|---|---|
| week |  |  |  | 0.0054 | 0.0032 | 0.952 | 1.81e-08 |
| month | 0.0370 | 0.0356 | 0.851 | -0.0001 | 0.0125 | 0.495 | 3.49e-06, 1.38e-06 |
| quarter | 0.1062 | 0.1135 | 0.825 | 0.0415 | 0.0474 | 0.809 | 1.70e-04, 6.06e-05 |
| year | 0.3987 | 0.3150 | 0.897 | 0.0477 | 0.1224 | 0.652 | 1.02e-02, 2.66e-03 |

### Kiểm định ghi trước: κ tăng theo tầm

- P(κ_quarter > κ_month) = 0.720 (κ_month 0.0370, κ_quarter 0.1062; hậu nghiệm xem như độc lập giữa các tầm).
- P(κ_year > κ_quarter) = 0.809 (κ_quarter 0.1062, κ_year 0.3987; hậu nghiệm xem như độc lập giữa các tầm).
- P(κ_year > κ_month) = 0.873 (κ_month 0.0370, κ_year 0.3987; hậu nghiệm xem như độc lập giữa các tầm).
- Lưu ý: κ đo bằng lợi suất của cả tầm, nên tầm dài tự có κ lớn hơn. Quy về mỗi tháng: month 0.0370, quarter 0.0354, year 0.0332. Theo đơn vị mỗi tháng, chưa thấy κ tăng theo tầm.

Cuối đoạn kiểm định (bản giả ngoài mẫu, hậu nghiệm tại kỳ lập cuối năm 2022):

- month: κ 0.0214 (P>0 0.980), β -0.0011 (P>0 0.451)
- week: β 0.0047 (P>0 0.978)
- quarter: κ 0.0646 (P>0 0.948), β 0.0278 (P>0 0.783)
- year: κ 0.2251 (P>0 0.849), β 0.0253 (P>0 0.573)

## Ghi chú phương pháp

- Bộ lọc chỉ dùng các kỳ có end_date sau mốc prior (bản kiểm định: sau 2014-12-31; bản v1.0: sau 2022-12-31), nên không kỳ nào vắt qua mốc bị bỏ. Giữa hai lần cập nhật, phương sai hậu nghiệm tăng Q mỗi kỳ đã trôi qua.
- Hậu nghiệm của tầm chồng lấn là trung bình các chuỗi lệch pha; phương sai = trung bình phương sai các chuỗi cộng hiệp phương sai giữa trung bình các chuỗi. Trong một chuỗi, kỳ liền sau có thể chồng lên kỳ trước tối đa khoảng 3 tuần, vì tầm tính theo phiên còn ngày lập tính theo tháng.
- Khoảng 80% của bản v1.0 hiệu chỉnh bằng phần dư của bản kiểm định (≤ 2022), không phải của chính bản v1.0 (bản v1.0 chưa có kỳ ngoài mẫu đến hạn).
- Khối B: cấu hình chọn theo IC 2020–2022 trong 18 cấu hình rồi báo chính IC đó, nên IC của Khối B ở đây lạc quan (giống 0.9).
- ω cho các ngày 2019–2020 bằng prior (chưa có cặp quý nào trước 2020), nên ICC đầu kỳ dùng ω chưa học từ dữ liệu.


## Khối A

ω chung 0.637 (90%: 0.579–0.691), τ 0.099, 7859 cặp quý đến 2022-12-31. Gibbs viết tay trên xấp xỉ chuẩn (không có PyMC).

| Ngành ICB2 | ω | 90% | Số cặp |
|---|---|---|---|
| 0500 | 0.597 | 0.405–0.757 | 58 |
| 1300 | 0.570 | 0.491–0.646 | 408 |
| 1700 | 0.536 | 0.406–0.651 | 615 |
| 2300 | 0.625 | 0.545–0.702 | 1647 |
| 2700 | 0.688 | 0.609–0.769 | 1209 |
| 3300 | 0.660 | 0.517–0.809 | 88 |
| 3500 | 0.716 | 0.641–0.795 | 713 |
| 3700 | 0.724 | 0.637–0.818 | 374 |
| 4500 | 0.611 | 0.502–0.710 | 239 |
| 5300 | 0.618 | 0.474–0.751 | 159 |
| 5500 | 0.606 | 0.448–0.748 | 209 |
| 5700 | 0.700 | 0.594–0.817 | 220 |
| 6500 | 0.645 | 0.485–0.805 | 30 |
| 7500 | 0.643 | 0.528–0.757 | 934 |
| 8300 | 0.638 | 0.452–0.815 |  |
| 8500 | 0.750 | 0.628–0.894 | 46 |
| 8600 | 0.646 | 0.567–0.724 | 686 |
| 8700 | 0.567 | 0.363–0.723 | 54 |
| 9500 | 0.532 | 0.331–0.684 | 167 |
| other | 0.637 | 0.455–0.812 |  |

Dự báo ROE: dùng baseline theo quy tắc ghi trước (results/v3/roe_forecast_eval.csv).

| Tầm | Tín hiệu | IC | t | Số kỳ | Độ phủ |
|---|---|---|---|---|---|
| month | ICC_rel | 0.0309 | 1.02 | 44 | 0.482 |
| month | BM | 0.0416 | 1.15 | 47 | 0.980 |
| month | EP | 0.0436 | 2.10 | 47 | 0.849 |
| quarter | ICC_rel | 0.0376 | 0.76 | 42 | 0.480 |
| quarter | BM | 0.0500 | 0.82 | 45 | 0.980 |
| quarter | EP | 0.0619 | 1.90 | 45 | 0.850 |
| year | ICC_rel | 0.1360 | 2.65 | 32 | 0.502 |
| year | BM | 0.2413 | 3.30 | 35 | 0.983 |
| year | EP | 0.1030 | 1.75 | 35 | 0.842 |

Độ phủ ICC trên universe tháng 2020–2022: 0.510. Mẫu IC: 2019–2022.

## Khối B

| Tầm | h | w | IC | t | Q5−Q1 (gộp) | Số cấu hình |
|---|---|---|---|---|---|---|
| week | 260 | 0.75 | 0.0091 | 0.74 | 0.0015 | 18 |
| month | 60 | 0.25 | 0.0178 | 0.74 | 0.0088 | 18 |
| quarter | 60 | 0.75 | -0.0411 | -1.18 | -0.0191 | 18 |
| year | 60 | 0.25 | -0.0327 | -1.36 | -0.0576 | 18 |
