# Stock atlas: v5 giai đoạn 4–6 của vnquant, chuyển vnquant thành "Stock atlas" trên trang cá nhân, rồi push

Mở session bằng `/model opus`, tại `D:\vnquant`. Thịnh muốn Claude làm hết và push. Thịnh có thể vắng mặt:
- không chờ trả lời;
- việc cần quyết thì ghi vào `docs/QUESTIONS_v6.md`, chọn phương án an toàn, làm tiếp;
- chỉ dừng hẳn ở các mục trong "Dừng hẳn".

Bước đầu tiên:
1. Chép nguyên văn prompt này vào `D:\vnquant\docs/PLAN_v6.md`.
2. Tìm bản clone của repo trang cá nhân: thư mục có remote `buiducthinh4869/buiducthinh4869.github.io`. Thử `D:\`, `D:\buiducthinh4869.github.io`, `C:\Users\User\Documents`. Không thấy thì clone vào `D:\buiducthinh4869.github.io`. Gọi thư mục này là PERSONAL.
3. Đọc trước khi làm:
   - vnquant: `docs/PLAN_v5.md`, `docs/QUESTIONS_v5.md`, `docs/IO_MAP_v5.md`, `docs/DATA_v5.md`, `docs/DIAG_v5.md`, `docs/REPORT_v5.md`, `site/CLAUDE.md`, `docs/legal.md`;
   - trang cá nhân: `PERSONAL/CLAUDE.md` (toàn bộ, nhất là các mục Housing atlas, Trade atlas, Hero version 2.0, Design rules), mã `assets/trade_hero_*.js`, `assets/housing_map.js`, `assets/atlas_toc.js`, `assets/trade_bar.js`, `assets/trade_terms.js`.

Nguyên tắc công bố A–I, `site/CLAUDE.md` (vnquant) và `PERSONAL/CLAUDE.md` đều có hiệu lực. Khi vnquant và trang cá nhân khác nhau về thiết kế, trang cá nhân thắng.

# Bối cảnh
- vnquant: nhánh `v5` đã xong giai đoạn 0–3, chưa push; main có v4b.
- Mô hình mặc định fm-0.9. Kết quả kiểm định 2020–2022 và chẩn đoán nằm trong `docs/DIAG_v5.md`.
- Thịnh là nhà kinh tế. Ưu tiên diễn giải (mô hình đúng ở đâu, sai ở đâu, vì sao) trước độ chính xác. Người xem gồm cả người không chuyên.
- Phân tích theo đầu vào, đầu ra: chi phí đầu vào có giảm không, doanh thu kỳ vọng có tăng không, yếu tố nào ảnh hưởng.
- Đích cuối: một atlas mới trên trang cá nhân, "Stock atlas" / "Bản đồ cổ phiếu", cùng tinh thần với Storm, Housing, Carbon, Trade:
  - mở đầu bằng một hero 3D đẹp, sống động, nhiều thông tin như hero của Trade atlas và bản đồ 3D của Housing atlas;
  - sau đó là ba phần: (1) mô hình dự báo mã nào và tin được đến đâu; (2) mô hình làm gì từng bước, bước nào tốt, bước nào chưa, vì sao; (3) theo ngành và theo mã.

# Quyết định của Thịnh cho QUESTIONS_v5 (áp dụng ngay)
- Q1: giữ quy tắc (t = min |t NW|, |t bootstrap|; có nhãn Ngược chiều).
- Q2: ghi lưới khối B của v3 vào `results/experiments.jsonl`, tính vào DSR. Chạy lại backtest quý và năm để có DSR.
- Q3: không đổi cấu hình. Ghi "bỏ nhóm thanh khoản–quy mô–rủi ro" thành giả thuyết đăng ký trước trong `docs/PREREG_v5.md`, chỉ kiểm khi mở holdout.
- Q4: ưu tiên cao nhất, làm trước giai đoạn 4.
  - Kiểm `vnq/features.py`: thời điểm của MOM, REV, BETA, ROOM; thiên lệch sống sót năm 2015.
  - Viết test chứng minh mỗi tín hiệu tại t chỉ dùng dữ liệu ≤ t.
  - Có lỗi thì sửa, chạy lại chẩn đoán, cập nhật DIAG_v5 và các số trên trang, ghi rõ trong REPORT_v6.
- Q5: giữ. Tầm năm ghi rõ hệ số hiệu chỉnh dựa trên khoảng 2 kỳ độc lập.
- Q6, Q7, Q8: đồng ý các lựa chọn đã làm.
- Q9: thay cột P(vượt) ở trang mã bằng tỷ lệ vượt thực tế của nhóm hạng.
- Q10: chấp nhận cửa sổ 2019Q2–2022Q4, chỉ dùng σ năm đã công bố gần nhất. Kết quả tầng 2 ghi là "thăm dò", không đổi mô hình mặc định. Phép thử thật của khối D là holdout.
- Q11:
  - dùng World Bank Pink Sheet (giá tháng m biết từ ngày 10 tháng m+1);
  - dùng tỷ giá trung tâm NHNN (ghi nguồn);
  - các nguồn khác giữ dừng;
  - ghi rõ trên trang: v5 đo phía chi phí và tỷ giá; phía doanh thu dựa trên đà doanh thu của doanh nghiệp và giá đầu ra có trong Pink Sheet.
- Q12: duyệt IO_MAP kèm các sửa đổi ở mục "IO_MAP bản chốt".
- Q13: giữ cổng.
  - t với 14 bậc tự do;
  - tỷ lệ đúng chiều ΔGM có khoảng tin cậy 90% nằm trên 50%;
  - báo theo từng ngành dù cổng gộp đạt hay không.
- Q14: nâng ngưỡng lên 125. Ghi danh sách chính xác các lần thử còn lại vào PREREG_v5.md trước khi chạy. DSR tính trên tổng số thật.
- Thêm dòng `!data/raw/v5/SOURCES.md` vào `.gitignore`.

# IO_MAP bản chốt (sửa `docs/IO_MAP_v5.md`, đóng băng, ghi ngày)
1. Trọng số w_{s,m} là tỷ trọng trên toàn bộ nguyên vật liệu, không chuẩn hóa về 1 trong phần có giá. Thêm hàng "không có giá" với Δln P = 0.
2. Đổi giá USD sang VND cho đầu vào nhập khẩu: Δln P^VND = Δln P^USD + Δln e. Bỏ hạng mục tỷ giá riêng cho chi phí. Hạng mục tỷ giá riêng chỉ dùng cho doanh thu xuất khẩu và nợ USD (X_i trong D4).
3. Thép tách ba nhóm:
   - liên hợp (HPG; TIS nếu báo cáo thường niên xác nhận lò cao): quặng 0,6, than 0,3, không có giá 0,1;
   - hạ nguồn tôn, ống (HSG, NKG, VGS, POM nếu dùng phôi mua ngoài): đầu vào HRC không có giá → quặng 0,3 và than 0,15 làm đại diện có độ trễ, kẽm 0,1, không có giá 0,45;
   - phân phối (TLH, SMC, TVN, các mã thương mại khác): loại khỏi khối D.
4. Phân bón: kiểm trong báo cáo thường niên công thức giá khí đầu vào của DPM, DCM.
   - Nếu gắn với giá dầu FO: dùng dầu Brent làm đại diện.
   - Nếu không xác minh được: giữ chỉ số khí, ghi vào QUESTIONS_v6.
5. Thực phẩm và đồ uống tách nhóm con, mỗi nhóm trọng số riêng:
   - mía đường (SBT, QNS, LSS): đường là đầu ra (+), chi phí chủ yếu là mía (không có giá);
   - bia (SAB, SMB): lúa mạch 0,3, nhôm 0,25, không có giá 0,45;
   - thức ăn chăn nuôi và chăn nuôi (DBC, BAF): ngô 0,4, khô đậu tương 0,3, không có giá 0,3;
   - sữa (VNM): không có giá → loại khỏi khối D;
   - thực phẩm tiêu dùng (KDC): dầu cọ 0,3, đường 0,1, không có giá 0,6;
   - tập đoàn đa ngành (MSN, PAN, MCH nếu là công ty con của MSN): loại.
6. Dệt may tách:
   - sợi (STK và các mã kéo sợi): dầu (xơ polyester) 0,5, bông 0,2 nếu có kéo sợi bông, không có giá 0,3;
   - may mặc (TNG, MSH, M10, TCM phần may): bông 0,15, dầu 0,1, không có giá 0,75.
7. Độ trễ đăng ký trước:
   - 1 quý cho thép, phân bón, nhựa, hóa chất (tồn kho dài);
   - 0 cho các ngành còn lại.
   Không thử phương án khác.
8. Điện: dấu 0 cho giá nhiên liệu (hợp đồng mua bán điện với EVN chuyển phần lớn chi phí nhiên liệu). Loại REE (đa ngành). Thủy điện không có nguồn lượng mưa: ghi giới hạn.
9. Danh sách mã bổ sung tay: giữ, đóng băng kèm quy tắc (mã có trong universe từ 2018, ICB4 thiếu, ngành theo báo cáo thường niên).

Ghi các sửa đổi này là phiên bản chốt trước khi nhìn bất kỳ kết quả tầng 1 nào.

# Phần A: vnquant v5 giai đoạn 4–6 (tự động, theo docs/PLAN_v5.md)
- Giai đoạn 4 (tầng 1), theo PLAN_v5 và IO_MAP bản chốt. Áp cổng Q13.
  - Cổng gộp không đạt: không làm tầng 2. Ghi kết quả tầng 1 theo ngành, trung thực, cho trang ("dự báo chi phí chưa giúp dự báo biên lợi nhuận ở các ngành X, Y; đạt ở Z").
  - Cổng đạt: làm tiếp giai đoạn 5.
- Giai đoạn 5, theo PLAN_v5:
  - so sánh tầng lồng nhau, nghiên cứu sự kiện, biến thể a–e;
  - mọi kết quả trên 2019Q2–2022Q4 ghi là thăm dò;
  - không đổi mô hình mặc định;
  - đề xuất `final_config` nhưng KHÔNG commit `results/final_config.json`.
- Giai đoạn 6: thay vì làm trên `site/` của vnquant, làm thẳng trên Stock atlas (Phần B).
- Gọi reviewer sau giai đoạn 4 và 5 (brief như PLAN_v5). Sửa các lỗi nặng.
- Gộp `v5` vào `main` của vnquant khi Phần B xong và mọi kiểm tra qua.

# Phần B: Stock atlas trên trang cá nhân

## B1. Dữ liệu
- vnquant thêm lệnh `python -m vnq atlas-export --dest "<PERSONAL>/data/stocks"`.
  - Lệnh chạy `vnq publish`, rồi kiểm tra.
  - Chỉ chép sang `data/stocks/` khi mọi kiểm tra qua, như cách s09 của Trade atlas làm.
  - Không ai sửa tay `data/stocks/`.
- Các tệp chép sang:
  - mọi JSON trang cần (`top_bottom`, `scoreboard`, `diag`, `forecasts_v3`, `posterior`, `calib`, `model_compare`, `screener` rút gọn, `stock/<SYM>.json`, tệp khối D, tệp hero mới);
  - `meta.json` (version "1.0", data_date, changelog, nguồn, giấy phép, các cổng).
- Kiểm tra trong `atlas-export`:
  - (1) không có trường giá, khối lượng, chuỗi giá, khuyến nghị hay giá mục tiêu Vietcap;
  - (2) không có kết quả thực tế (outcome) nào có end_date ≥ 2023-01-01 (holdout);
  - (3) 30 số ngẫu nhiên khớp `results/`;
  - (4) tổng dung lượng lần tải đầu của trang dưới 3 MB, các `stock/` tải theo nhu cầu.
- Hero cần thêm `hero.json`:
  - mỗi mã: s, tên VI/EN, ngành (nhóm con nếu thuộc khối D), vốn hóa, ước lượng đã hiệu chỉnh và thô bốn... ba tầm (tháng, quý, năm), hạng, tỷ lệ vượt thực tế của nhóm hạng, cú sốc chi phí khối D nếu có;
  - các ngày xếp hạng quá khứ ≤ 2022-12 có kết quả đã biết (ước lượng tháng và lợi suất vượt thị trường thực tế tháng sau, đã làm tròn);
  - các ngày 2023 trở đi chỉ có ước lượng, không có kết quả.

## B2. Trang `stocks.html`
Nav và vị trí:
- "Stock atlas" / "Bản đồ cổ phiếu", mục thứ năm trong menu Atlases (sau Trade).
- Thêm vào menu trên mọi trang, kể cả trang blog. Trên `stocks.html`, nhóm Atlases có `is-current`.
- Không thêm teaser vào research.html (không có bài nghiên cứu đi kèm). Ghi QUESTIONS_v6 hỏi Thịnh có muốn không.

Code:
- `window.SA`, tệp `assets/stocks_*.js`, mỗi tệp dưới 40 KB, bảng chữ `SA.add(en, vi)`.
- Tooltip dựng bằng `textContent`. Mọi hình vẽ lại khi `langchange` và khi đổi độ rộng.
- Trạng thái trong hash bằng `replaceState`: `#s=HPG,FPT&h=quarter&sv=2d&th=light`.
- Cache tag `?v=<ngày+chữ>`.

Thiết kế theo `PERSONAL/CLAUDE.md`:
- giấy, mực, font Newsreader và Be Vietnam Pro, khung 72rem, breakpoint 1000px;
- `.at-head` (câu hỏi bên trái, `.at-how` bên phải), `.hs-take` tối đa hai câu;
- hướng dẫn bằng lời thường gấp trong `details` (`.at-primer`), thuật ngữ có chú giải kiểu `trade_terms.js`, mục lục `atlas_toc.js`;
- About gấp trong `details`.

Màu:
- năm mã cao, năm mã thấp: đúng PLAN_v4;
- vượt thị trường `#9a5b2c`, kém thị trường `#4e6876`, chưa qua phép thử `#b9b5ac`;
- màu ngành: một bộ phân biệt, kiểm bằng script palette của skill dataviz (CVD và thị lực thường), đủ 19 ngành. Nhóm ngành nhỏ dùng tông nhạt của ngành mẹ.

Chân trang `stocks.html` thêm hai dòng pháp lý của vnquant (EN và VI) ngay trên chân trang chung.

Không có từ cấm, không có câu nhân quả, không có "tốt", "tăng mạnh", "giảm mạnh". Diễn đạt theo kiểu "mô hình ước lượng", "thường", "phù hợp với".

## B3. Hero 3D: "Thành phố thị trường"
`section.sa-hero` ngay sau tiêu đề và thanh trang. Không gian là một thành phố:
- Mỗi ngành là một khu đất. Khu đất xếp theo treemap squarified, diện tích tỷ lệ tổng vốn hóa của ngành. Mỗi mã là một tòa nhà trong khu của ngành.
- Đáy tòa nhà tỷ lệ căn bậc hai vốn hóa, xếp lưới trong khu theo vốn hóa giảm dần.
- Chiều cao là ước lượng vượt thị trường đã hiệu chỉnh của tầm đang chọn. Dương thì nhô lên, màu nâu. Âm thì chìm xuống dưới mặt đất thành hố, màu xanh xám, mặt đất trong mờ để thấy hố.
- Năm mã cao và năm mã thấp nhất có nhãn và màu đúng PLAN_v4. Các mã khác theo thang nâu, xanh xám nhạt.

Công nghệ, như hero của Trade atlas (`trade_hero_core.js`):
- three.js 0.170 ES module từ jsDelivr (unpkg dự phòng), InstancedMesh, nhãn trên lớp phủ HTML hoặc canvas;
- ba mức full, lite, flat theo đúng logic `X.tier()`;
- mức flat là Canvas 2D isometric hoặc treemap nhiệt, cùng API;
- xử lý mất WebGL, nút Thử lại;
- chủ đề Tối (mặc định) và Sáng, hash `th=light`;
- chép và đổi tên logic sang `stocks_hero_*.js`. Không sửa tệp trade.

Điều khiển:
- Thanh Xoay, kéo, + và −, chụm hai ngón trên cảm ứng;
- không tự xoay, không zoom bằng con lăn;
- 2D/3D (2D là treemap phẳng tô màu theo ước lượng);
- tầm: Tháng, Quý, Năm;
- tô màu theo: ước lượng, tỷ lệ vượt thực tế của nhóm hạng, ngành, cú sốc chi phí (khối D; chỉ hiện khi tầng 1 đạt cổng);
- tìm mã;
- danh sách "10 cao nhất" (6 trên điện thoại);
- thẻ khi rê chuột: tên, ngành, vốn hóa, hạng, ước lượng hiệu chỉnh và thô, tỷ lệ vượt thực tế của nhóm hạng, P/E, P/B, ROE, nhận định độ tin cậy của tầm;
- bấm một tòa nhà để ghim mã vào thanh trang (tối đa 4 mã) và bay tới khu đó.

Câu chuyện cuộn theo bước (như trade hero), mỗi bước một câu sinh từ dữ liệu:
- 0 "Thị trường hôm nay": thành phố phẳng, các khu ngành.
- 1 "Mô hình xếp hạng": tòa nhà mọc lên và hố chìm xuống theo ước lượng thô.
- 2 "Tin được đến đâu?": các tòa nhà co về mức đã hiệu chỉnh. Thấy được ước lượng thô phóng đại khoảng 1/b_within lần. Bảng điểm hiện trên sân khấu.
- 3 "Đã đúng chưa?": phát lại các ngày xếp hạng 2016–2022. Tòa nhà là ước lượng, vòng sáng trên nóc là lợi suất thực tế tháng sau. Đếm số lần nhóm cao thắng nhóm thấp. Dừng lâu ở 2022, khi tín hiệu biến mất. Không có ngày nào sau 2022 có kết quả.
- 4 "Chi phí đầu vào":
  - nếu tầng 1 đạt cổng: tô các khu sản xuất theo cú sốc chi phí của quý chưa báo cáo;
  - nếu không đạt: hiện độ chính xác tầng 1 theo ngành và nói thẳng là chưa đạt.
- 5 "Khám phá": mở mọi điều khiển.

Reduced-motion: không chuyển cảnh; bước chuyển ngay sang trạng thái cuối; Play chỉ chạy khi người đọc bấm.

## B4. Các phần sau hero
Thanh trang `.sa-gbar` dính, như `.ta-gbar` của Trade:
- tối đa 4 mã ghim, mỗi mã một màu nhận diện (chip, × để bỏ);
- tìm mã;
- chọn tầm.
Mọi hình theo thanh này.

- Phần I "Mô hình dự báo mã nào, tin được đến đâu?":
  - chùm đường năm mã cao, năm mã thấp (port `vnq_top.js`), ma trận, hình nhỏ;
  - bảng "Tin được đến đâu?";
  - so sánh fm-0.9 và struct-1.0.
- Phần II "Mô hình làm gì?":
  - sáu thẻ bước (dữ liệu → tín hiệu → trọng số λ → ước lượng → hiệu chỉnh → kết quả); mỗi thẻ có một câu, một hình, nhận định kèm số, phương trình gấp (KaTeX từ cdnjs nếu vừa 40 KB, nếu không thì chữ);
  - biểu đồ thác nước cho mã đang chọn;
  - bản đồ thất bại (năm × nhóm tín hiệu, ngành);
  - hình hiệu chỉnh 10 nhóm;
  - mục "Mô hình cập nhật niềm tin theo Bayes ra sao?" (prior → posterior, ghi rõ struct-1.0);
  - thẻ "Khối đầu vào–đầu ra" với kết quả tầng 1 theo ngành và kết quả tầng lồng nhau (ghi "thăm dò").
- Phần III "Theo ngành":
  - mỗi ngành: chỉ số chi phí đầu vào so với biên lợi nhuận gộp theo quý;
  - hệ số chuyển chi phí π_s kèm dải;
  - mô hình dự báo ngành này tốt hay kém;
  - xếp hạng các mã trong ngành.
  - Ngành tài chính và bất động sản: ghi "khối đầu vào–đầu ra chưa áp dụng".
- Phần IV "Một mã" (như mục 12 của Trade, `.ta-tool2`):
  - câu nhận định đầu;
  - thẻ hai mô hình (tỷ lệ vượt thực tế thay P(vượt));
  - cơ cấu chi phí σ;
  - cú sốc chi phí và tỷ giá;
  - đóng góp từng khối;
  - lịch sử ước lượng so với thực tế (đến 2022);
  - ICC so với ngành.
  - So sánh cạnh nhau các mã đã ghim.
- About (gấp):
  - nguồn và giấy phép (Vietcap phi thương mại, World Bank CC BY 4.0, NHNN);
  - phương pháp đầy đủ với mọi phương trình (mô hình fm-0.9, struct-1.0, khối D, hiệu chỉnh, kiểm định);
  - holdout còn đóng;
  - số lần thử và DSR;
  - giới hạn;
  - phiên bản, changelog;
  - liên kết repo vnquant.

## B5. vnquant sau khi chuyển
- Các trang trong `site/` của vnquant thành trang chuyển hướng:
  - `index.html` → `/stocks.html`;
  - `stock.html?s=X` → `/stocks.html#s=X`;
  - các trang cũ trỏ về mục tương ứng.
  Dùng `meta refresh` và liên kết; giữ `.nojekyll`.
- `site/data/` vẫn do `vnq publish` ghi, để lịch sử dữ liệu còn trong repo vnquant.
- Cập nhật `site/CLAUDE.md` của vnquant: trang hiển thị đã chuyển sang trang cá nhân.
- Thêm mục "Stock atlas (stocks.html)" vào `PERSONAL/CLAUDE.md`, cùng cách viết các atlas khác: cấu trúc, mã, hợp đồng dữ liệu `data/stocks/`, lệnh dựng lại, cổng, màu, cache tag.

# Kiểm tra trước khi push (tất cả phải qua)
1. Test của vnquant qua. Test mới:
   - thời điểm tín hiệu (Q4);
   - không có outcome holdout trong `data/stocks/`;
   - không có giá;
   - số trên trang khớp JSON;
   - quét `stocks.html` tìm số gõ tay (như kiểm tra của carbon atlas; dòng trích dẫn đánh dấu `data-num-ok`).
2. QA Playwright (`D:\vnquant\scripts\qa_atlas.py`, có `--url` để chạy trên trang thật):
   - 1440 và 375 px, EN và VI;
   - mức full, lite, flat (`#gl=`);
   - `--reduced`;
   - không lỗi console, không cuộn ngang;
   - mỗi tệp JS dưới 40 KB, lần tải đầu dưới 3 MB;
   - hero vẽ được ở cả ba mức;
   - bàn phím: Tab tới thanh trang, danh sách, ô ma trận; Enter mở thẻ.
   Ảnh lưu ở `D:\vnquant\report\shots\atlas\`.
3. Các trang khác của trang cá nhân không vỡ:
   - menu Atlases có 5 mục trên mọi trang;
   - Housing, Trade, Storm, Carbon vẫn tải, không lỗi console.
4. Reviewer độc lập (subagent `reviewer`), brief:
   "Bạn không viết code này. Đọc D:\vnquant\docs\PLAN_v6.md, PERSONAL/CLAUDE.md (mục Stock atlas), PERSONAL/stocks.html, PERSONAL/assets/stocks_*.js, PERSONAL/data/stocks/ và ảnh trong report/shots/atlas/. Kiểm tra:
   (1) không có giá, không có kết quả holdout, chân trang pháp lý đủ;
   (2) 20 số trên trang khớp JSON, JSON khớp results/;
   (3) màu đúng PLAN_v4 và bảng ngành đã kiểm;
   (4) câu chữ không nhân quả, không từ cấm, nhãn thăm dò đúng chỗ;
   (5) hero chạy ở ba mức, không tự xoay, reduced-motion tắt chuyển cảnh;
   (6) 375 px đọc được, vùng chạm ≥ 44 px trên cảm ứng, bàn phím dùng được;
   (7) menu Atlases đúng trên mọi trang.
   Liệt kê vấn đề theo mức nghiêm trọng, kèm file:line và cách sửa."
   Sửa mọi lỗi nặng, chạy lại QA.
5. Reviewer thứ hai, chỉ xem ảnh (subagent `general-purpose`, brief riêng): so ảnh hero với ảnh hero của housing.html và trade.html ở cùng kích thước. Nêu chỗ chưa cùng tinh thần (mật độ thông tin, nhãn chồng nhau, màu, khoảng trắng). Sửa các điểm rõ ràng.

# Push
- Chỉ push khi mọi kiểm tra ở trên qua.
- Trang cá nhân:
  - nhánh `stock-atlas` → gộp vào `main` → push;
  - chờ GitHub Pages xong (`gh run list`);
  - chạy `qa_atlas.py --url https://buiducthinh4869.github.io`.
- vnquant: gộp `v5` vào `main`, push (chuyển hướng hoạt động sau khi trang cá nhân đã lên).
- Nếu QA trên trang thật lỗi:
  - sửa và push lại;
  - lỗi nặng không sửa được trong 3 lần thử thì revert commit gộp ở trang cá nhân, push bản revert, báo cáo.

# Dừng hẳn (không push)
- Bất kỳ việc nào cần mở holdout hoặc commit `results/final_config.json`.
- Kiểm tra Q4 phát hiện rò rỉ thông tin tương lai, và sửa xong thì các số chính thay đổi quá 0,02 ở IC: dừng trước push, báo Thịnh.
- Kiểm tra pháp lý trong `atlas-export` không qua.
- Cần đổi nội dung các mục "Content facts" của PERSONAL/CLAUDE.md.

# Báo cáo khi xong
Ngắn, trong `D:\vnquant\docs\REPORT_v6.md`, và nhắc ở cuối phiên:
- đường dẫn trang thật;
- kết quả tầng 1 theo ngành bằng lời thường;
- kết quả review;
- những gì để lại trong QUESTIONS_v6.

# Phụ lục: reviewer
Nếu chưa có `~/.claude/agents/reviewer.md`, tạo:
---
name: reviewer
description: Independent check of econometric and code logic after implementation - sample construction, identification assumptions, clustering, sign and magnitude sanity.
tools: Read, Grep, Glob, Bash
model: opus
---
You did not write this code. Check it against the stated design. List problems ranked by severity with file:line and a concrete fix. Do not edit files.
