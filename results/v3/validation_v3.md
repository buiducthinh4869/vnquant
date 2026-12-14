# Kiểm định v3: struct-1.0 so với fm-0.9 (2020–2022)

Sinh bởi `python -m vnq model bayes`. Đoạn 2020–2022 là đoạn kiểm định; holdout 2023–2026 chưa mở.
Trước 2022 mẫu có thiên lệch sống sót (docs/survivorship.md). Mọi số dưới đây đều chịu thiên lệch này.

## So sánh theo tầm

IC: rank IC trung bình theo kỳ, t Newey–West (trễ 4/4/6/12). Q5−Q1 sau phí: chênh lệch lợi suất vượt thị trường trung bình nhóm cao nhất trừ nhóm thấp nhất mỗi kỳ, trừ phí 0,4% một vòng mua bán nhân tỷ lệ mã mới so với kỳ trước cùng chuỗi, tính theo đơn vị của tầm. Dốc hiệu chỉnh: hệ số hồi quy gộp của thực tế lên dự báo đã hiệu chỉnh (0.9: mu_cal; 1.0: trung bình hậu nghiệm). Phủ 80%: tỷ lệ thực tế nằm trong khoảng 80% (mục tiêu 0,80).

| Tầm | Mô hình | IC | t | Q5−Q1 sau phí | t | Dốc hiệu chỉnh | P(dốc > 0) | Phủ 80% | Brier | Số kỳ |
|---|---|---|---|---|---|---|---|---|---|---|
| month | struct-1.0 | 0.0113 | 0.32 | 0.0110 | 0.66 | -0.190 | 0.733 | 0.717 | 0.2525 | 35 |
| month | fm-0.9 | 0.0586 | 2.51 | 0.0075 | 0.52 | 0.082 | 0.865 | 0.722 | 0.2513 | 35 |
| quarter | struct-1.0 | -0.0062 | -0.11 | 0.0269 | 0.50 | -0.236 | 0.821 | 0.752 | 0.2564 | 33 |
| quarter | fm-0.9 | 0.0551 | 1.52 | 0.0482 | 1.97 | 0.248 | 0.962 | 0.740 | 0.2530 | 33 |
| year | struct-1.0 | 0.0183 | 0.53 | 0.0471 | 0.69 | -1.743 | 0.647 | 0.726 | 0.2866 | 23 |
| year | fm-0.9 | 0.0642 | 8.02 | 0.1263 | 4.78 | 0.177 | 1.000 | 0.724 | 0.2876 | 23 |

### Tầm v1.0 thua

- month: v1.0 thua ở IC, phủ 80% xa 0,80 hơn, dốc hiệu chỉnh xa 1 hơn.
- quarter: v1.0 thua ở IC, Q5−Q1 sau phí, dốc hiệu chỉnh xa 1 hơn.
- year: v1.0 thua ở IC, Q5−Q1 sau phí, dốc hiệu chỉnh xa 1 hơn.

## Hệ số hậu nghiệm bản v1.0 (prior đến 2022, chưa có kỳ trực tiếp đến hạn)

| Tầm | κ (TB) | κ (sd) | P(κ > 0) | β (TB) | β (sd) | P(β > 0) | Q chéo (κ, β) |
|---|---|---|---|---|---|---|---|
| month | 0.0373 | 0.0325 | 0.874 | -0.0002 | 0.0097 | 0.492 | 3.28e-06, 1.43e-06 |
| quarter | 0.1060 | 0.1016 | 0.852 | 0.0411 | 0.0367 | 0.869 | 1.52e-04, 6.03e-05 |
| year | 0.4578 | 0.2958 | 0.939 | 0.0442 | 0.0864 | 0.696 | 1.16e-02, 2.71e-03 |

### Kiểm định ghi trước: κ tăng theo tầm

- P(κ_quarter > κ_month) = 0.740 (κ_month 0.0373, κ_quarter 0.1060; hậu nghiệm xem như độc lập giữa các tầm).
- P(κ_year > κ_quarter) = 0.870 (κ_quarter 0.1060, κ_year 0.4578; hậu nghiệm xem như độc lập giữa các tầm).
- P(κ_year > κ_month) = 0.921 (κ_month 0.0373, κ_year 0.4578; hậu nghiệm xem như độc lập giữa các tầm).

Cuối đoạn kiểm định (bản giả ngoài mẫu, hậu nghiệm tại kỳ lập cuối năm 2022):

- quarter: κ 0.0673 (P>0 0.957), β 0.0252 (P>0 0.765)
- month: κ 0.0228 (P>0 0.987), β -0.0013 (P>0 0.442)
- year: κ 0.2438 (P>0 0.941), β 0.0153 (P>0 0.549)

## Khối A

ω chung 0.658 (90%: 0.588–0.724), τ 0.155, 9821 cặp quý đến 2022-12-31. Gibbs viết tay trên xấp xỉ chuẩn (không có PyMC).

| Ngành ICB2 | ω | 90% | Số cặp |
|---|---|---|---|
| 0500 | 0.536 | 0.268–0.772 | 88 |
| 1300 | 0.640 | 0.531–0.748 | 479 |
| 1700 | 0.482 | 0.351–0.610 | 724 |
| 2300 | 0.621 | 0.541–0.700 | 1943 |
| 2700 | 0.675 | 0.594–0.756 | 1445 |
| 3300 | 0.678 | 0.498–0.859 | 110 |
| 3500 | 0.697 | 0.621–0.773 | 871 |
| 3700 | 0.742 | 0.654–0.831 | 456 |
| 4500 | 0.601 | 0.461–0.735 | 340 |
| 5300 | 0.629 | 0.462–0.795 | 187 |
| 5500 | 0.602 | 0.432–0.769 | 253 |
| 5700 | 0.789 | 0.682–0.899 | 283 |
| 6500 | 0.716 | 0.515–0.925 | 44 |
| 7500 | 0.660 | 0.531–0.786 | 1133 |
| 8300 | 0.969 | 0.891–1.045 | 70 |
| 8500 | 0.780 | 0.675–0.886 | 96 |
| 8600 | 0.670 | 0.595–0.744 | 919 |
| 8700 | 0.422 | 0.242–0.592 | 162 |
| 9500 | 0.535 | 0.313–0.739 | 212 |
| other | 0.658 | 0.385–0.922 |  |

Dự báo ROE: dùng baseline theo quy tắc ghi trước (results/v3/roe_forecast_eval.csv).

| Tầm | Tín hiệu | IC | t | Số kỳ | Độ phủ |
|---|---|---|---|---|---|
| month | ICC_rel | 0.0357 | 1.12 | 44 | 0.578 |
| month | BM | 0.0416 | 1.15 | 47 | 0.980 |
| month | EP | 0.0461 | 2.00 | 47 | 0.949 |
| quarter | ICC_rel | 0.0472 | 0.94 | 42 | 0.574 |
| quarter | BM | 0.0500 | 0.82 | 45 | 0.980 |
| quarter | EP | 0.0635 | 1.81 | 45 | 0.949 |
| year | ICC_rel | 0.1522 | 3.18 | 32 | 0.584 |
| year | BM | 0.2413 | 3.30 | 35 | 0.983 |
| year | EP | 0.1107 | 1.80 | 35 | 0.941 |

Độ phủ ICC trên universe tháng 2020–2022: 0.610. Mẫu IC: 2019–2022.

## Khối B

| Tầm | h | w | IC | t | Q5−Q1 (gộp) | Số cấu hình |
|---|---|---|---|---|---|---|
| month | 60 | 0.25 | 0.0178 | 0.74 | 0.0088 | 18 |
| quarter | 60 | 0.75 | -0.0411 | -1.18 | -0.0191 | 18 |
| year | 60 | 0.25 | -0.0327 | -1.36 | -0.0576 | 18 |
