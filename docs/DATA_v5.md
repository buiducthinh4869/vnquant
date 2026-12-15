# Dữ liệu cho khối D (đầu vào–đầu ra), v5 giai đoạn 3

Ngày khảo sát: 15/12/2026. Mục đích: xem có đủ dữ liệu để dự báo kết quả kinh doanh theo quý (tầng 1, giai đoạn 4) cho các ngành sản xuất hay không, và có dựng được đúng thời điểm không. Không nhìn lợi suất ở giai đoạn này.

Tóm tắt:

| Nguồn | Có không | Tần suất | Ngày công bố | Độ phủ 2010–2026 | Điều khoản | Đề xuất |
|---|---|---|---|---|---|---|
| BCTC Vietcap: doanh thu, giá vốn, SG&A, nợ vay | Có | Quý | Có (known_date) | 2018–2026 | Vietcap cho phép, phi thương mại | Dùng |
| Vietcap NOTE: chi phí theo yếu tố σ | Có (năm), ít (quý) | Năm; quý 35–46% số báo cáo | Có (publicDate) | 2018–2025, 76–82% số báo cáo năm | Như trên | Dùng bản năm |
| Doanh thu theo bộ phận | Không | | | | | Bỏ |
| Trạng thái ngoại tệ ròng X_i | Không | | | | | Thay bằng dấu theo ngành |
| World Bank Pink Sheet | Có | Tháng | Không có bản lưu theo ngày; công bố đầu tháng sau | 1960–11/2026 | CC BY 4.0 | Dùng, trễ 1 tháng |
| Giá trong nước (thép, xi măng, lợn hơi, urê) | Chưa tìm được chuỗi công khai có ngày | | | | | Dừng |
| Cục Thống kê (NSO) | Có | Tháng | Có lịch công bố; lịch sử chưa kiểm | Chưa kiểm | Ghi nguồn khi dùng lại; chưa thấy điều khoản đầy đủ | Dừng đến khi Thịnh quyết |
| NHNN: lãi suất, tín dụng, tỷ giá trung tâm | Có | Ngày, tháng | Có ngày trên trang | Tỷ giá trung tâm từ 2016 | Không thấy điều khoản | Dừng đến khi Thịnh quyết |
| Kế hoạch lợi nhuận ĐHĐCĐ | Không có trong dữ liệu hiện có | Năm | | | HOSE, HNX: chưa đọc được điều khoản | Dừng |

Khối D chỉ dựng được từ 2018 (BCTC quý và NOTE bắt đầu 2018). Vì σ năm 2018 công bố khoảng tháng 3/2019, các quý ước lượng được trước holdout là khoảng 2019Q2–2022Q4, tức 15 quý. Theo năm, đó là dưới 50% của khoảng 2010–2026 mà PLAN_v5 hỏi; theo mã, độ phủ σ là 76–82%. Xem QUESTIONS_v5 Q10.

## 1. Từ BCTC đã có (Vietcap)

Nguồn: `data/parquet/fs_quarterly_pit.parquet`, `fs_annual_pit.parquet` (docs/INVENTORY_v5.md), và phần NOTE tải ở giai đoạn này (`vnq/v5/fetch_note.py`, `data/raw/v5/vci_note/`, 711 mã phi tài chính, không commit).

- Doanh thu, giá vốn (COGS/doanh thu), SG&A, nợ vay ngắn và dài hạn, chi phí lãi vay: theo quý từ 2018, có known_date (ngày phiên đầu sau ngày công bố). Độ phủ theo năm ở results/v5/inventory_coverage.csv: doanh thu 99–100% báo cáo năm, nợ vay ngắn hạn 87–92%, chi phí lãi vay 90–94%.
- Chi phí sản xuất kinh doanh theo yếu tố (σ_{i,m}): trường NOTE noc140 (tổng), noc141 (nguyên vật liệu), noc142 (nhân công), noc143 (khấu hao), noc144 (dịch vụ mua ngoài).
  - Báo cáo năm: 504–671 báo cáo mỗi năm 2018–2025; tỷ lệ có số dương cho tổng và nguyên vật liệu 0,76–0,82 (results/v5/note_coverage_year.csv).
  - Báo cáo quý: chỉ 35–46% có số. Một số công ty ghi lũy kế từ đầu năm (HPG 2024: quý 2 là 65,4 nghìn tỷ, quý 4 bằng cả năm), số khác ghi riêng từng quý (DPM). Không dùng bản quý.
  - Mỗi bản ghi có publicDate, createDate, updateDate. Báo cáo năm công bố trung vị 86 ngày sau 31/12 (90% trong 107 ngày). Đúng thời điểm: dùng σ của năm gần nhất có publicDate < ngày dự báo. σ là cơ cấu chậm đổi, nên dùng σ năm trước cho các quý sau là hợp lý.
  - Theo ngành ICB2 (results/v5/note_coverage_sector.csv), tỷ trọng nguyên vật liệu trung vị: tài nguyên cơ bản 0,59, hóa chất 0,59, thực phẩm đồ uống 0,73, hàng cá nhân (dệt may) 0,53, điện nước 0,20, xây dựng vật liệu 0,34. Ngành có độ phủ thấp: du lịch giải trí 0,46, dịch vụ tài chính 0,56, công nghệ 0,58.
  - NOTE không tách nguyên vật liệu theo loại hàng hóa. Vì vậy tỷ trọng từng hàng hóa m trong chi phí phải lấy từ bảng ánh xạ ngành (docs/IO_MAP_v5.md), nhân với σ nguyên vật liệu của từng mã.
- Doanh thu theo bộ phận: không có trong dữ liệu Vietcap đã tải. Không dùng.
- Trạng thái ngoại tệ ròng X_i: không có. Đề xuất thay bằng dấu theo ngành (xuất khẩu: +, nhập nguyên liệu bằng USD hoặc vay USD: −), ghi trong IO_MAP.
- Ngày công bố BCTC từng quý (known_date): có, dùng cho nghiên cứu sự kiện ở giai đoạn 5.
- Điều khoản: Vietcap cho phép dùng phi thương mại (docs/legal.md). Chỉ công bố số suy ra (σ dạng tỷ lệ, dự báo biên), không công bố bản thô.

## 2. Giá hàng hóa

**World Bank Commodity Price Data (Pink Sheet).**
- Tệp: CMO-Historical-Data-Monthly.xlsx, tải ngày 15/12/2026 (bản tháng 12/2026, số liệu đến 11/2026), lưu `data/raw/v5/worldbank/CMO-Historical-Data-Monthly_202612.xlsx`.
- Tần suất: tháng, 1960M01–2026M11; 71 chuỗi giá, đủ số liệu từ 2010.
- Chuỗi liên quan: dầu thô (Brent, trung bình), than Úc, khí tự nhiên (Mỹ, châu Âu, chỉ số), LNG Nhật, quặng sắt, nhôm, đồng, kẽm, urê, DAP, TSP, quặng phosphate, kali clorua, bông A Index, cao su (TSR20, RSS3), đường thế giới, ngô, lúa mì, khô đậu tương, dầu cọ, gạo Việt Nam 5%, bột cá, tôm (Mexico).
- Không có: thép (HRC, phôi), than luyện cốc, hạt nhựa PE/PP/PVC, clinker, lợn hơi, sữa bột.
- Ngày công bố: Pink Sheet ra vào đầu tháng sau (thường 2–3 ngày làm việc đầu tháng). World Bank không lưu các bản cũ theo ngày, nên không có vintage. Giá thị trường hiếm khi bị sửa. Đề xuất đúng thời điểm: giá tháng m chỉ dùng từ ngày 10 tháng m+1.
- Điều khoản: World Bank Open Data theo giấy phép CC BY 4.0, ghi nguồn khi dùng.
- Cách tải: https://www.worldbank.org/en/research/commodity-markets, mục "Monthly prices" (tệp xlsx), tải thủ công hoặc bằng curl. Sheet "Monthly Prices", tiêu đề ở dòng 5.

**Giá trong nước** (thép xây dựng, HRC trong nước, xi măng, lợn hơi, urê trong nước): chưa tìm được chuỗi công khai có ngày công bố và điều khoản rõ. Hiệp hội Thép, Bộ Công Thương, Bộ Nông nghiệp có bản tin rời rạc dạng PDF hoặc tin bài. Theo quy tắc PLAN_v5: dừng nguồn này, ghi QUESTIONS_v5 Q11.

## 3. Vĩ mô

**Cục Thống kê (NSO, nso.gov.vn; gso.gov.vn không còn phân giải tên miền).**
- Có báo cáo kinh tế xã hội hằng tháng: chỉ số sản xuất công nghiệp theo ngành, sản lượng sản phẩm chủ yếu (thép, xi măng, phân urê, điện, ...), bán lẻ hàng hóa, xuất khẩu theo mặt hàng (dệt may, thủy sản, chất dẻo, ...).
- Ngày công bố: có lịch phổ biến thông tin (https://www.nso.gov.vn/lich-pho-bien-thong-tin/, bản 2027 dạng PDF). Hai báo cáo gần nhất ra ngày 03/11/2026 và 03/12/2026. Chưa kiểm lịch các năm 2010–2022.
- Số liệu tháng là ước tính, được sửa ở tháng sau. Không có vintage; muốn đúng thời điểm phải đọc từng báo cáo tháng gốc (bản tin, PDF) và lấy số công bố lần đầu.
- Độ phủ và định dạng tải: chưa kiểm (mục số liệu thống kê chưa mở).
- Điều khoản: chân trang ghi "Bản quyền thuộc Cục Thống kê" và yêu cầu ghi nguồn khi đăng lại. Chưa thấy trang điều khoản riêng.
- Quyết định tạm: dừng nguồn này đến khi Thịnh quyết (Q11). Nếu dùng: lấy số công bố lần đầu, dùng từ ngày công bố + 1 phiên.

**Ngân hàng Nhà nước (sbv.gov.vn).**
- Tỷ giá trung tâm USD/VND hằng ngày (trang tỷ giá; cơ chế tỷ giá trung tâm từ 04/01/2016), lãi suất NHNN và liên ngân hàng (cổng dttktt.sbv.gov.vn, không truy cập được bằng lệnh tự động hôm nay), dư nợ tín dụng đối với nền kinh tế (tháng, công bố trễ và không theo lịch cố định).
- Điều khoản: chỉ thấy dòng bản quyền ở chân trang, không thấy điều khoản dùng lại.
- Quyết định tạm: dừng đến khi Thịnh quyết (Q11). Tỷ giá là số công khai từng ngày, rủi ro điều khoản thấp; lãi suất liên ngân hàng và tín dụng chủ yếu cần cho khuôn ngân hàng (ngoài khối D).

## 4. Kế hoạch lợi nhuận tại đại hội cổ đông

- Không có trong dữ liệu hiện có: events.parquet của Vietcap chỉ có cổ tức (DIV) và phát hành (ISS).
- Nguồn gốc: nghị quyết ĐHĐCĐ công bố trên HOSE, HNX và trang công ty, thường dạng PDF, không có cấu trúc. HOSE có API tin công khai (docs/tier2_margin.md), HNX lỗi chứng chỉ khi tải tự động. Chưa đọc được điều khoản của cả hai sở.
- Quyết định tạm: dừng (Q11). Đây là mốc phụ trong PLAN_v5, không cần cho tầng 1.

## 5. Tệp và lệnh

- `python -m vnq.v5.fetch_note` (tải NOTE, có resume, 1 yêu cầu/giây), `python -m vnq.v5.fetch_note --coverage` (ghi results/v5/note_coverage_year.csv, note_coverage_sector.csv).
- `data/raw/v5/SOURCES.md` (không commit vì /data/ bị gitignore): nguồn, ngày tải, giấy phép của từng tệp thô; nội dung như mục 1–2 ở trên.
