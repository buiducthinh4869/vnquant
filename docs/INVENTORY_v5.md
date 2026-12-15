# Kiểm kê dữ liệu v5 (giai đoạn 0, 15/12/2026)

Sinh bởi `python -m vnq.v5.inventory`. Số liệu: `results/v5/inventory_coverage.csv`, `inventory_lag.csv`, `inventory_notes.csv`.

## Kết luận ngắn

- BCTC có từ quý 1/2018 đến quý 3/2026, theo quý (lengthReport 1–4) và theo năm (lengthReport 5). Không có BCTC trước 2018. Mọi khối dùng BCTC vì vậy chỉ có 2018–2022 để ước lượng trước holdout: khoảng 20 quý.
- Doanh thu, giá vốn, lợi nhuận gộp, chi phí bán hàng, chi phí quản lý, lợi nhuận có ở gần như mọi báo cáo (98–100%).
- Nợ vay có ở bảng cân đối: vay ngắn hạn khoảng 87–91% báo cáo, vay dài hạn 65–81% (phần thiếu phần lớn là mã không có vay dài hạn, nguồn ghi rỗng thay cho 0). Chi phí lãi vay 87–90%.
- **Thuyết minh chi phí sản xuất kinh doanh theo yếu tố: không có trong dữ liệu đã tải.** Từ điển chỉ tiêu của Vietcap có mục này (NOTE, trường `noc140` Chi phí sản xuất theo yếu tố, `noc141` nguyên liệu vật liệu, `noc142` nhân công, `noc143` khấu hao, `noc144` dịch vụ mua ngoài, `noc145` chi phí khác bằng tiền), nhưng `vnq/vci.py` chỉ tải ba phần INCOME_STATEMENT, BALANCE_SHEET, CASH_FLOW. Khả năng tải phần NOTE xét ở giai đoạn 3 (docs/DATA_v5.md).
- **Doanh thu theo bộ phận: không có.** Từ điển chỉ tiêu không có trường nào về bộ phận kinh doanh hay địa lý cho doanh nghiệp phi tài chính.
- **Trạng thái ngoại tệ ròng: không có trực tiếp.** Có các đại diện gián tiếp: lãi, lỗ tỷ giá chưa thực hiện trong dòng tiền (`cfa4`, 43–56% báo cáo quý khác 0), chênh lệch tỷ giá trong vốn chủ (`bsa85`, khoảng 14%), và phần NOTE có lãi, lỗ chênh lệch tỷ giá đã và chưa thực hiện (`noc127`, `noc128`, `noc136`, `noc137`) nếu tải được.
- known_date có ở 100% báo cáo. Đây là max(ngày công bố, ngày tạo, ngày cập nhật) + 1 phiên, tức ngày bản số hiện tại (đã sửa lại) được biết. Với nghiên cứu sự kiện quanh ngày công bố, ngày này có thể muộn hơn ngày công bố lần đầu (xem độ trễ quý 4 dưới đây); `publicDate_is` gần ngày công bố lần đầu hơn.

## Các bảng parquet (data/parquet)

| Bảng | Số dòng | Nội dung |
|---|---|---|
| prices_daily, prices | 5,2 triệu | giá, khối lượng, khối ngoại theo phiên (không công bố) |
| calendar, market, state, index | 6.400–15.000 | lịch phiên, lợi suất thị trường, sigma_z, trend |
| features_{month,week,wm} | 49.827 / 213.066 | 16 đặc trưng, raw và z, cột thiếu |
| panel_{week,month,quarter,year} | như trên | đặc trưng + lợi suất vượt tương lai (holdout bị che) |
| fs_quarterly(_pit), fs_annual(_pit) | 40.502 / 12.623 | BCTC 755 cột (isa/isb/isi/iss kết quả kinh doanh; bsa/bsb/bsi/bss cân đối; cfa/cfb/cfi/cfs lưu chuyển tiền; 43 cột nos của công ty chứng khoán), kèm known_date |
| events(_pit), insider(_pit), prop(_pit) | 28.926 / 8.862 / 165.217 | sự kiện doanh nghiệp, giao dịch nội bộ, tự doanh |
| instruments | 3.896 | mã, sàn, ICB cấp 2 (`icbCode2`); không có ICB cấp 3–4 |
| company | 41 | hồ sơ (có rating, giá mục tiêu Vietcap: không dùng) |
| ratios | 1.288 | pit = False, không dùng |

Ngành chỉ có ICB cấp 2. Các ngành của khối D (thép, phân bón, dệt may, thủy sản, nhựa, xi măng) nằm chung trong các nhóm cấp 2 lớn (1700, 1300, 3700, 3500, 2300). Cần phân ngành mịn hơn: xem DATA_v5.md mục 1.

## Độ phủ theo năm (mã phi tài chính trong universe tháng của năm đó)

Tỷ lệ báo cáo có giá trị khác rỗng và khác 0. Mẫu số: báo cáo quý (hoặc năm) của các mã phi tài chính (ICB2 khác 8300, 8500, 8700) có mặt trong `panel_month` năm đó.

### Báo cáo quý

| Năm | Số báo cáo | Số mã | Doanh thu | Giá vốn | LN gộp | CP bán hàng | CP quản lý | CP lãi vay | DT tài chính | CP tài chính | Vay ngắn hạn | Vay dài hạn | Lãi/lỗ tỷ giá chưa TH (CF) | CL tỷ giá (VCSH) | Khấu hao (CF) | Tồn kho | CP theo yếu tố | DT bộ phận |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2018 | 1.087 | 273 | 0,99 | 0,99 | 0,99 | 0,87 | 1,00 | 0,90 | 1,00 | 0,96 | 0,91 | 0,81 | 0,46 | 0,15 | 0,79 | 0,99 | 0 | 0 |
| 2019 | 1.056 | 264 | 1,00 | 1,00 | 1,00 | 0,87 | 1,00 | 0,90 | 1,00 | 0,96 | 0,91 | 0,79 | 0,50 | 0,16 | 0,86 | 0,97 | 0 | 0 |
| 2020 | 1.290 | 324 | 0,99 | 0,99 | 0,99 | 0,85 | 1,00 | 0,88 | 1,00 | 0,96 | 0,90 | 0,75 | 0,50 | 0,14 | 0,84 | 0,97 | 0 | 0 |
| 2021 | 2.131 | 534 | 0,98 | 0,97 | 0,98 | 0,78 | 1,00 | 0,87 | 0,99 | 0,94 | 0,87 | 0,68 | 0,44 | 0,13 | 0,81 | 0,96 | 0 | 0 |
| 2022 | 1.940 | 489 | 0,98 | 0,98 | 0,98 | 0,80 | 0,99 | 0,87 | 0,99 | 0,94 | 0,89 | 0,70 | 0,43 | 0,13 | 0,82 | 0,97 | 0 | 0 |
| 2023 | 1.557 | 390 | 0,98 | 0,98 | 0,99 | 0,82 | 0,99 | 0,89 | 0,99 | 0,96 | 0,88 | 0,71 | 0,46 | 0,15 | 0,83 | 0,97 | 0 | 0 |
| 2024 | 1.571 | 397 | 0,99 | 0,99 | 0,99 | 0,84 | 1,00 | 0,89 | 1,00 | 0,97 | 0,89 | 0,70 | 0,53 | 0,14 | 0,83 | 0,97 | 0 | 0 |
| 2025 | 1.595 | 399 | 0,99 | 0,99 | 0,99 | 0,83 | 1,00 | 0,90 | 1,00 | 0,97 | 0,88 | 0,70 | 0,53 | 0,14 | 0,84 | 0,97 | 0 | 0 |
| 2026 (Q1–Q3) | 978 | 327 | 0,99 | 0,99 | 0,99 | 0,86 | 1,00 | 0,89 | 1,00 | 0,97 | 0,88 | 0,71 | 0,56 | 0,19 | 0,89 | 0,98 | 0 | 0 |

2010–2017: không có BCTC (0 cho mọi khoản mục).

### Báo cáo năm

| Năm | Số mã | Doanh thu | Giá vốn | CP lãi vay | Vay ngắn hạn | Vay dài hạn | Lãi/lỗ tỷ giá chưa TH (CF) | Khấu hao (CF) | CP theo yếu tố |
|---|---|---|---|---|---|---|---|---|---|
| 2018 | 274 | 1,00 | 1,00 | 0,94 | 0,90 | 0,78 | 0,66 | 0,95 | 0 |
| 2019 | 264 | 1,00 | 1,00 | 0,92 | 0,92 | 0,80 | 0,66 | 0,97 | 0 |
| 2020 | 327 | 0,99 | 0,99 | 0,91 | 0,90 | 0,73 | 0,68 | 0,97 | 0 |
| 2021 | 551 | 0,99 | 0,98 | 0,90 | 0,87 | 0,65 | 0,59 | 0,92 | 0 |
| 2022 | 498 | 0,99 | 0,99 | 0,90 | 0,87 | 0,68 | 0,59 | 0,95 | 0 |
| 2023 | 391 | 0,98 | 0,98 | 0,90 | 0,89 | 0,70 | 0,62 | 0,95 | 0 |
| 2024 | 399 | 0,99 | 0,99 | 0,92 | 0,88 | 0,69 | 0,68 | 0,95 | 0 |
| 2025 | 407 | 0,99 | 0,99 | 0,93 | 0,87 | 0,70 | 0,67 | 0,96 | 0 |

## Độ trễ công bố (ngày từ cuối quý đến known_date, trung vị)

Quý 1: 32–49 ngày; quý 2: 56–61 (gồm bán niên soát xét); quý 3: 29; quý 4: 86–90, phân vị 90% tới 140–320 ngày. Quý 4 trễ vì known_date lấy ngày cập nhật muộn nhất (thường là khi số kiểm toán thay số tự lập). Hệ quả cho khối D: (1) dự báo đúng thời điểm phải dùng known_date, không dùng hạn nộp; (2) nghiên cứu sự kiện quanh ngày công bố nên dùng `publicDate_is` và ghi rõ, vì known_date của quý 4 thường là ngày số đã sửa.

## Hệ quả cho các khoản mục của Spec D

| Spec | Cần | Có trong dữ liệu? |
|---|---|---|
| D1 σ_{i,m} | chi phí theo yếu tố (năm) | Chưa: có trong từ điển (NOTE `noc140`–`noc145`), chưa tải |
| D2 COGS/Rev, GM | isa3, isa4, isa5 | Có, 98–100% |
| D3 g^R | isa3 theo quý | Có |
| D4 L_i | bsa56 + bsa71 | Có (vay ngắn 87–91%, dài 65–81%) |
| D4 X_i | trạng thái ngoại tệ ròng | Không; chỉ có đại diện (cfa4, NOTE lãi/lỗ tỷ giá) |
| D5 SGA | isa9 + isa10 | Có |
| Doanh thu bộ phận | thuyết minh bộ phận | Không |
| known_date | ngày biết số | Có, 100% |
