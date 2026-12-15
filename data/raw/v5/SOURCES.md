# data/raw/v5: nguồn dữ liệu thô (tệp thô không commit; chỉ tệp này được commit; xem docs/DATA_v5.md)

| Thư mục / tệp | Nguồn | Ngày tải | Điều khoản | Cách tải lại |
|---|---|---|---|---|
| vci_note/{SYM}.json.gz (711 mã phi tài chính) | Vietcap IQ API, financial-statement section NOTE (thuyết minh BCTC: chi phí theo yếu tố noc140–noc144), năm 2018–2025 và quý 2018–2026, có publicDate | 15/12/2026 | Vietcap cho phép dùng phi thương mại (docs/legal.md); chỉ công bố số suy ra | python -m vnq.v5.fetch_note (resume, 1 yêu cầu/giây) |
| worldbank/CMO-Historical-Data-Monthly_202612.xlsx | World Bank Commodity Price Data (Pink Sheet), giá tháng 1960M01–2026M11 | 15/12/2026 | CC BY 4.0, ghi nguồn "World Bank Commodity Price Data (The Pink Sheet)" | https://www.worldbank.org/en/research/commodity-markets, mục Monthly prices |
| worldbank/pink_monthly.csv | Sheet "Monthly Prices" của tệp trên, chuyển sang CSV (cột = tên chuỗi) | 15/12/2026 | như trên | đọc lại tệp xlsx bằng openpyxl (vnq/v5/tier1.py ghi chú cách làm) |
| worldbank/gem_DPANUSSPB_VNM.json | World Bank Global Economic Monitor (nguồn 15), DPANUSSPB: tỷ giá VND/USD trung bình tháng, 2005M01–2026M08 | 15/12/2026 | CC BY 4.0, ghi nguồn "World Bank, Global Economic Monitor" | https://api.worldbank.org/v2/country/VNM/indicator/DPANUSSPB?source=15&format=json&per_page=1000&date=2005M01:2026M12 |

Tỷ giá: Thịnh chọn tỷ giá trung tâm NHNN (PLAN_v6, Q11), nhưng sbv.gov.vn trả 403 với lệnh tải tự động ngày 15/12/2026. Thay bằng chuỗi GEM của World Bank (trung bình tháng, giấy phép rõ), dùng tháng m từ ngày 10 tháng m+1 như Pink Sheet. Ghi docs/QUESTIONS_v6.md.

Giữ dừng: Cục Thống kê (nso.gov.vn), giá trong nước, nghị quyết ĐHĐCĐ.
