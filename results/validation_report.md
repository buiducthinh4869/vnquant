# Báo cáo đoạn kiểm định 2020–2022 (04/12/2026)

Cấu hình chọn theo quy tắc ghi trước. Danh mục N = 10, vùng giữ M = 20.
Số cấu hình đã thử (results/experiments.jsonl): 76.

| tầm | h | w | λ¹ | rank IC | t IC | kỳ | Q5−Q1 | t Q5−Q1 | p đơn điệu | dốc hiệu chỉnh | vượt/năm sau phí | Sharpe | sụt giảm lớn nhất | turnover | DSR | mức |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| week | 260 | 0.75 | có | 0.0224 | 2.15 | 155 | 0.0031 | 1.42 | 0.220 | 0.21 | -0.093 | -0.26 | -0.492 | 0.36 | 0.08 | B |
| month | 60 | 0.25 | không | 0.0586 | 2.51 | 35 | 0.0282 | 2.59 | 0.602 | 0.68 | 0.270 | 1.01 | -0.211 | 0.58 | 0.90 | A |
| quarter | 60 | 0.25 | có | 0.0551 | 1.52 | 33 | 0.0528 | 2.14 | 0.003 | 0.36 | 0.225 | 0.87 | -0.176 | 0.60 | 0.84 | B |
| year | 36 | 0.25 | không | 0.0642 | 8.02 | 23 | 0.1337 | 5.01 | 0.128 | 0.12 | 0.266 | 0.98 | -0.225 | 0.64 | 0.89 | A |


IC theo năm, tầm week: {2020: 0.0366, 2021: 0.0133, 2022: 0.0167}
IC theo năm, tầm month: {2020: 0.0883, 2021: 0.0774, 2022: 0.0055}
IC theo năm, tầm quarter: {2020: 0.1187, 2021: 0.0905, 2022: -0.0769}
IC theo năm, tầm year: {2020: 0.0545, 2021: 0.0747}

Ghi chú:
- rank IC: tương quan hạng giữa dự báo và lợi nhuận vượt thực tế, trung bình theo kỳ, t Newey–West.
- p đơn điệu: kiểm định Patton–Timmermann cho năm nhóm, giả thuyết không là không đơn điệu.
- dốc hiệu chỉnh < 1: dự báo quá tự tin.
- DSR: xác suất Sharpe thật > 0 sau khi tính số cấu hình đã thử.
