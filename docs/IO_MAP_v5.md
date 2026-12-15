# Bảng ánh xạ ngành → chi phí đầu vào và chỉ báo cầu (đăng ký trước), v5 giai đoạn 3

Trạng thái: **dự thảo, chờ Thịnh duyệt.** Viết ngày 15/12/2026, trước khi nhìn bất kỳ lợi suất hay kết quả kinh doanh nào gắn với các chỉ báo dưới đây. Sau khi Thịnh duyệt, bảng này cố định cho giai đoạn 4–5; mọi thay đổi sau đó là một lần thử mới, ghi vào results/experiments.jsonl.

## Quy ước

- Cú sốc chi phí của mã i trong quý q: c_{i,q} = σ^{NVL}_i · Σ_m w_{s,m} · Δln P_{m,q}, với σ^{NVL}_i là tỷ trọng nguyên vật liệu trong chi phí theo yếu tố của báo cáo năm gần nhất đã công bố (docs/DATA_v5.md, mục 1), w_{s,m} là tỷ trọng hàng hóa m trong nguyên vật liệu của ngành s (bảng dưới, tổng bằng 1 trong phần có giá), Δln P_{m,q} là thay đổi log giá trung bình quý so với cùng quý năm trước, chỉ dùng giá tháng m từ ngày 10 tháng m+1.
- Dấu kỳ vọng ghi cho biến mục tiêu của tầng 1:
  - ΔGM: thay đổi biên lợi nhuận gộp so với cùng quý năm trước;
  - g^R: tăng trưởng doanh thu so với cùng quý năm trước.
  - "−" ở chi phí nghĩa là giá đầu vào tăng đi cùng ΔGM giảm nếu ngành không chuyển hết sang giá bán. Hệ số chuyển giá π_s ước lượng ở giai đoạn 4; dấu đăng ký ở đây là dấu của tác động lên ΔGM khi π_s < 1.
  - "+" ở giá đầu ra hay chỉ báo cầu nghĩa là đi cùng g^R tăng (và ΔGM tăng nếu giá đầu ra).
- Chỉ báo cầu của Cục Thống kê (IIP theo ngành, sản lượng, xuất khẩu theo mặt hàng, bán lẻ) chỉ dùng nếu Thịnh cho dùng nguồn này (QUESTIONS_v5 Q11). Nếu không, tầng 1 chạy với chi phí đầu vào và giá đầu ra từ World Bank, cộng xu hướng doanh thu của chính mã.
- Tỷ giá USD/VND (nếu được dùng): dấu theo ngành, ghi ở cột cuối.
- Thành viên ngành: theo mã ICB cấp 4 của Vietcap khi có. ICB4 chỉ có cho 349 trong 614 mã phi tài chính của universe, thiếu nhiều mã lớn (DPM, DCM, DGC, BMP, HSG, HT1, ANV). Danh sách bổ sung bằng tay ghi rõ dưới đây (chỉ các mã có trong universe từ 2018, đã kiểm trong instruments.parquet); Thịnh duyệt cả danh sách này.

## Bảng

| Ngành | Thành viên | Chi phí đầu vào (World Bank) và w_{s,m} | Giá đầu ra / chỉ báo cầu | Dấu kỳ vọng | USD/VND |
|---|---|---|---|---|---|
| Thép | ICB4 1757 (20 mã: HPG, NKG, TLH, SMC, TVN, VGS, POM, TIS, VCA, ...) và HSG | Quặng sắt 0,6 (−); than Úc, thay cho than luyện cốc 0,3 (−); kẽm 0,1 (−, tôn mạ) | IIP sản xuất kim loại (+); sản lượng xi măng, đại diện xây dựng (+); không có giá thép đầu ra (thiếu HRC) | ΔGM: quặng −, than −, kẽm −. g^R: cầu + | − (nhập quặng, than) |
| Phân bón | DPM, DCM, LAS, BFC, DDV, SFG | Khí tự nhiên, chỉ số 0,6 (− cho DPM, DCM); quặng phosphate 0,4 (− cho DDV; LAS tự khai thác, dấu 0) | Giá urê (+ cho DPM, DCM); giá DAP (+ cho DDV); gạo Việt Nam 5% (+, thu nhập nông dân) | Urê, DAP: ΔGM +, g^R +. Khí: ΔGM − | + (giá bán theo giá quốc tế) |
| Hóa chất | DGC, CSV, PAT, PLC, HVT | Quặng phosphate 0,4 (DGC tự khai thác một phần: dấu −, yếu); dầu thô 0,3 (−); than Úc 0,3 (−, điện cho lò phốt pho) | DAP (+, cầu phốt pho cho phân bón); IIP hóa chất (+) | Chi phí −; DAP + | + (DGC xuất khẩu) |
| Thực phẩm và đồ uống | ICB4 3577, 3533, 3537 (VNM, MSN, KDC, QNS, SBT, LSS, PAN, MCH, SAB, SMB, ...) và DBC, BAF | Đường thế giới 0,3 (−; + cho SBT, QNS, LSS vì là đầu ra); lúa mạch 0,15 (− cho bia); ngô 0,25 (− cho thức ăn chăn nuôi DBC, BAF); khô đậu tương 0,2 (−); dầu cọ 0,1 (− cho KDC) | Bán lẻ hàng hóa (+); IIP thực phẩm, đồ uống (+); không có giá sữa bột, lợn hơi | Chi phí −; đường + cho nhà máy đường; bán lẻ + | − (nhập nguyên liệu) |
| Dệt may | ICB4 3763 (TCM, TNG, MSH, STK, VGT, M10, ...) | Bông A Index 0,6 (−); dầu thô, đại diện xơ polyester 0,4 (−) | Xuất khẩu dệt may (+) | Chi phí −; xuất khẩu + | + (xuất khẩu) |
| Thủy sản | VHC, ANV, IDI, FMC, MPC, CMX, ACL | Bột cá 0,5 (−, thức ăn); khô đậu tương 0,5 (−) | Giá tôm (+ cho FMC, MPC, CMX); xuất khẩu thủy sản (+) | Chi phí −; tôm +; xuất khẩu + | + (xuất khẩu) |
| Nhựa | BMP, NTP, AAA, APH, DAG, RDP | Dầu thô Brent, đại diện hạt PE/PP/PVC 0,8 (−); khí tự nhiên 0,2 (−) | Sản lượng xi măng, đại diện xây dựng (+ cho BMP, NTP); xuất khẩu chất dẻo (+ cho AAA) | Chi phí −; cầu + | − (nhập hạt nhựa) |
| Xi măng và vật liệu | HT1, BCC, BTS, HOM, VGC, VCS, PTB, KSB | Than Úc 0,7 (−); dầu thô 0,3 (−, vận chuyển) | Sản lượng xi măng (+); không có giá xi măng đầu ra | Chi phí −; cầu + | − (nhập than) |
| Điện | ICB4 7535 (14 mã: NT2, POW, PPC, QTP, REE, VSH, SJD, PGV, ...) và HND, GEG, CHP | Nhiệt điện than (QTP, HND, PPC): than Úc 1,0. Nhiệt điện khí (NT2, POW phần khí): khí, chỉ số 1,0. Thủy điện, tái tạo: không có chi phí nhiên liệu | Sản lượng điện (+); lượng mưa cho thủy điện: không có nguồn | Nhiên liệu: dấu 0 hoặc −, vì hợp đồng mua bán điện chuyển phần lớn chi phí nhiên liệu sang EVN; sản lượng + | − (vay USD, nhập than) |

## Ghi chú

- Hệ số w_{s,m} là ước lượng thô theo cơ cấu công nghệ của ngành, không ước lượng từ dữ liệu. Chúng chỉ quyết định cách gộp các giá thành một chỉ số chi phí ngành; giai đoạn 4 không chỉnh lại chúng theo kết quả.
- Với ngành mà hàng hóa vừa là đầu vào của mã này vừa là đầu ra của mã khác (đường, urê, tôm), dấu ghi theo từng mã như trong bảng.
- Các mã có σ^{NVL} thiếu ở báo cáo năm gần nhất: dùng trung vị σ của ngành cùng năm và đánh dấu.
- Giai đoạn 4 đánh giá theo ngành và gộp; mỗi ngành có ít mã (5–20), nên kết quả từng ngành sẽ nhiễu.

## Ngân hàng, tài chính và bất động sản (ngoài khối D ở v5)

Đề xuất khuôn riêng cho sau v5, chưa làm:
- Ngân hàng: NIM dự báo từ chênh lệch lãi suất cho vay và huy động (NHNN, lãi suất niêm yết), tăng trưởng tín dụng toàn hệ thống và hạn mức tín dụng của từng ngân hàng, chi phí dự phòng theo chu kỳ, thanh khoản (LDR, tỷ lệ vốn ngắn hạn cho vay trung dài hạn).
- Chứng khoán: giá trị giao dịch toàn thị trường dùng nội bộ (không công bố), dư nợ ký quỹ từ BCTC công ty chứng khoán, lãi suất liên ngân hàng.
- Bất động sản: doanh số bán (người mua trả tiền trước, doanh thu chưa thực hiện trong BCTC), hàng tồn kho bất động sản, lãi suất cho vay mua nhà, tín dụng vào bất động sản, số dự án được cấp phép.
- Cần trước: điều khoản dùng số liệu NHNN (Q11).

## Bản chốt (15/12/2026, Thịnh duyệt Q12)

Bản đồ đóng băng trong mã: `vnq/v5/iomap.py` (FROZEN, GROUPS, SECTORS, SUBNAMES, EXCLUDED, `members()`). Mọi thay đổi sau ngày này là một lần thử mới và phải ghi vào `PREREG_v5.md` trước khi chạy.
- 19 nhóm con trong 9 ngành (thép tích hợp và hạ nguồn; urê theo dầu và theo khí; DAP; hóa chất; đường, bia, thức ăn chăn nuôi, tiêu dùng; sợi, may; cá tra, tôm; nhựa; xi măng; nhiệt điện than, khí, thủy điện).
- Mã bị loại và lý do: xem `docs/TIER1_v5.md`.
- Tỷ giá: World Bank GEM (USD/VND theo tháng) thay cho tỷ giá trung tâm NHNN (sbv.gov.vn trả 403 với truy cập tự động); ghi trong QUESTIONS_v6.
- Giá hàng hóa: World Bank Pink Sheet; tháng m coi là biết từ ngày 10 tháng m+1.
- Danh sách mã bổ sung tay giữ nguyên, đóng băng kèm quy tắc (mã có trong universe từ 2018, ICB4 thiếu, ngành theo báo cáo thường niên).
