# vnquant: prompt tổng v2 (thay thế mọi prompt và đoạn bổ sung trước)

Nhận ngày 04/12/2026, khoảng 22:30. Chép nguyên văn để làm việc tiếp sau khi ngữ cảnh được rút gọn. Chỗ nào mâu thuẫn với docs/PLAN.md thì theo bản này.

Ghi chú thực hiện (của Claude, không phải của prompt):
- Dữ liệu web nằm ở `site/data/` (đóng vai `site/public/data/` trong prompt); mọi đường dẫn và test dùng `site/data/`.
- Holdout chưa mở lúc nhận prompt. Tầm quý và phép so ba quy tắc thay rổ (mục C) chọn trên 2020–2022 trước khi ghi final_config.json và mở holdout.

---

# Bối cảnh
vnquant là dự án nghiên cứu của Thịnh, một nhà kinh tế. Mô hình xếp hạng cổ phiếu Việt Nam theo lợi nhuận vượt thị trường kỳ vọng ở các tầm tháng, quý, năm, rồi công khai toàn bộ ước lượng và toàn bộ kết quả, kể cả khi mô hình sai. Mục tiêu kép: ước lượng, và biết ước lượng sai ở cơ chế nào.

Trạng thái hiện tại: dữ liệu VCI, mô hình ba tầng (Fama–MacBeth, causal forest, LightGBM chẩn đoán) và một website demo đã có (site/, chạy local tại http://127.0.0.1:8765). Đọc docs/PROGRESS.md, docs/legal.md, site/CLAUDE.md, results/ trước khi làm. Holdout: nếu PROGRESS.md ghi đã mở thì KHÔNG mở lại; nếu chưa mở thì giữ quy trình khóa như cũ.

Việc lần này, theo thứ tự:
1. Áp Nguyên tắc công bố (mục A–I) vào code, dữ liệu và câu chữ.
2. Xây Sổ ghi minh bạch: lưu, chấm và công bố mọi rổ, mọi ước lượng.
3. Thêm tầm quý.
4. Gộp website thành một trang kiểu atlas, với phần đầu là rổ theo dõi và phần thứ hai là kết quả đến nay.
5. Nâng cấp biểu đồ theo phong cách Storm atlas và Housing atlas.
6. Tự động hóa và đăng công khai (chỉ khi đủ điều kiện pháp lý).

Làm tuần tự. Sau mỗi bước cập nhật docs/PROGRESS.md.

# NGUYÊN TẮC CÔNG BỐ (ưu tiên cao nhất, đứng trên mọi yêu cầu khác)

## A. Ngôn ngữ trung tính
- Trang mô tả mô hình làm gì, không bảo người đọc làm gì. Không câu mệnh lệnh hướng tới người đọc.
- Cấm (EN và VI, cả trong JSON hiển thị): nên mua, nên bán, khuyến nghị, cơ hội, tiềm năng, hấp dẫn, mã tốt, mua ngay, đột phá, vượt trội, buy, sell, recommend, recommendation, opportunity, potential, attractive. Viết test grep trên site/ và site/public/data/ để chặn.
- Dùng: "mô hình xếp hạng", "ước lượng lợi nhuận vượt thị trường", "khoảng 80%", "rổ theo dõi của mô hình, tháng MM/YYYY", "nằm trong/ngoài khoảng ước lượng", "đạt/không đạt".
- Câu chữ: câu ngắn, một ý một câu; không tính từ mạnh; không dấu ngoặc kép để nhấn mạnh; không gạch ngang dài để chèn ý; mức khẳng định khớp bằng chứng ("phù hợp với", "ước lượng cho thấy"; không "chứng minh", "làm tăng", "gây ra").
- Màu: không cặp xanh/đỏ kiểu mua/bán. Dải màu trung tính của site, luôn kèm dấu +/−.
- Câu cuối mọi trang: "Nội dung chỉ phục vụ nghiên cứu, không phải khuyến nghị đầu tư." / "Research only. Not investment advice."

## B. Cân xứng
- Mỗi kỳ công bố hai rổ cùng kích thước, cùng quy tắc, hiển thị ngang hàng: rổ đỉnh (20 mã xếp cao nhất) và rổ đáy (20 mã xếp thấp nhất), vùng giữ top/bottom 40.
- Phép thử chính: chênh lệch rổ đỉnh − rổ đáy sau chi phí.

## C. Tần suất
- Chụp dữ liệu: mỗi ngày. Bảng xếp hạng và ước lượng tầm tháng: mỗi tuần, tối thứ Sáu. Ước lượng tầm quý và năm: mỗi tháng.
- Rổ đỉnh và rổ đáy: hình thành phiên thứ Sáu cuối tháng, áp dụng từ giá mở cửa phiên kế tiếp. Kết quả theo dõi cập nhật mỗi ngày giao dịch trong sổ và mỗi tuần trên website.
- Trên đoạn kiểm định 2020–2022, so ba quy tắc thay rổ (hằng tuần; hằng tháng; hằng tháng có vùng giữ) theo lợi nhuận vượt thị trường sau chi phí và turnover. Ghi vào results/experiments.jsonl. Nếu kết quả khác đề xuất trên: báo Thịnh trước khi đổi.
- Không thay đổi giữa kỳ, trừ sửa lỗi dữ liệu; mọi lần sửa ghi vào changelog công khai.

## D. Đóng băng
- Mọi rổ và mọi bảng xếp hạng được đóng băng trước phiên đầu tiên áp dụng: file JSON trong ledger/frozen/, SHA-256 của file, commit git. Không bao giờ sửa, xóa hay tính lại một dự báo đã đóng băng.
- Mỗi bản đóng băng ghi: ngày hình thành, phiên áp dụng đầu tiên, phiên bản mô hình, ngày dữ liệu, toàn bộ ước lượng (không chỉ top), quy tắc chọn.

## E. Chấm kết quả (định nghĩa cố định)
- Cho mỗi mã và mỗi rổ, ở mỗi tầm (tháng 21 phiên, quý 63 phiên, năm 252 phiên), tính theo thứ tự hiển thị: (1) lãi/lỗ tuyệt đối; (2) so với thị trường (thị trường tự tính theo vốn hóa); (3) so với ngành (trung bình theo vốn hóa các mã cùng ngành ICB, không tính chính mã đó). Rổ: trọng số bằng nhau, sau chi phí (phí 0,15% mỗi chiều, thuế bán 0,1%), khớp giá mở cửa phiên sau, không mua được nếu đang ở giá trần, không bán được nếu đang ở giá sàn (ghi rõ mã nào bị ảnh hưởng).
- Đạt / không đạt (chấm theo (2), sau chi phí):
  - Rổ đỉnh: đạt nếu lợi nhuận vượt thị trường > 0.
  - Rổ đáy: đạt nếu lợi nhuận vượt thị trường < 0 (mô hình đúng hướng).
  - Chênh lệch đỉnh − đáy: đạt nếu > 0.
  - Từng mã: đúng hướng hay không; nằm trong hay ngoài khoảng 80%.
- Mã bị hủy niêm yết hoặc ngừng giao dịch trong kỳ: tính theo giá khớp cuối cùng, ghi chú rõ, không loại khỏi rổ.
- Trạng thái mỗi rổ ở mỗi tầm: "đang theo dõi" (kèm kết quả tạm tính đến ngày gần nhất) hoặc "đã đến hạn" (kết quả cuối, không đổi nữa).

## F. Sổ ghi minh bạch (toàn bộ, không chọn lọc)
- Một sổ duy nhất ledger/ledger.json và bản CSV, sinh tự động, gồm MỌI rổ và MỌI bảng xếp hạng tuần đã đóng băng, mới nhất trước. Mỗi dòng rổ: mã rổ (ví dụ T-2026-12 cho rổ đỉnh, B-2026-12 cho rổ đáy), ngày hình thành, phiên bản mô hình, hash, link commit, trạng thái từng tầm, kết quả (1)(2)(3) từng tầm, đạt/không đạt, số mã đúng hướng, số mã ngoài khoảng 80%.
- Lũy kế đến hiện tại, tính từ ngày ra mắt chính thức (rổ đầu tiên của phiên bản 1.0):
  - Đường giá trị lũy kế của chuỗi rổ đỉnh, chuỗi rổ đáy, chênh lệch và thị trường (đầu tư 100 vào ngày ra mắt, nối các rổ tháng liên tiếp), sau chi phí.
  - Tổng lợi nhuận tuyệt đối và vượt thị trường đến hôm nay của mỗi chuỗi.
  - Số rổ đạt / tổng số rổ đã đến hạn, theo từng tầm. Khi có từ 24 rổ đến hạn trở lên: thêm kiểm định nhị thức so với 50%.
  - Tỷ lệ mã ngoài khoảng 80%, đặt cạnh mốc kỳ vọng 20%.
- Lịch sử theo mã: mỗi lần một mã nằm trong rổ đỉnh hoặc rổ đáy, ước lượng lúc đó và kết quả.
- Bản thử: mọi kết quả sinh ra trước ngày ra mắt chính thức được ghi trong một mục riêng "Bản thử trước ra mắt, không tính vào kết quả", vẫn công khai, không xóa.
- Sửa lỗi dữ liệu làm đổi một kết quả đã đến hạn: giữ cả số cũ và số mới, ghi ngày sửa và lý do. Không ghi đè im lặng.
- Sổ ghi cập nhật tự động. KHÔNG cần ai duyệt. Không cơ chế nào được phép trì hoãn hay ẩn một kết quả xấu.

## G. Sổ sai lệch và phân rã
- Mỗi mã có lợi nhuận vượt thị trường thực tế dưới cận dưới khoảng 80% (rổ đỉnh) hoặc trên cận trên (rổ đáy) vào Sổ sai lệch.
- Phân rã tự động thành bốn phần định trước: (i) cơ chế định giá sai (λ thực tế − λ đang dùng, nhân z của mã); (ii) sự kiện mô hình không thấy: báo cáo tài chính, giao dịch nội bộ, sự kiện doanh nghiệp công bố trong kỳ, liệt kê kèm ngày; (iii) biến động riêng; (iv) thực thi: trần/sàn, chi phí.
- Lời giải thích ngoài bốn phần này ghi là "giả thuyết".
- Ghi chú cố định: với khoảng 80%, khoảng 2 trong 10 kết quả được kỳ vọng nằm ngoài khoảng ngay cả khi mô hình đúng.

## H. Tiêu chí kết luận mô hình thất bại (ghi trước, không đổi sau khi thấy kết quả)
Hiển thị trạng thái từng tiêu chí trên trang (đạt / cảnh báo / vi phạm):
1. Tỷ lệ kết quả ngoài khoảng 80% > 30%, sau ít nhất 100 quan sát.
2. Hệ số dốc hiệu chỉnh ngoài mẫu < 1 có ý nghĩa thống kê.
3. Rổ đỉnh thua rổ đáy (sau chi phí) 6 tháng liên tiếp.
4. Phần bù một cơ chế ngược dấu tiên nghiệm 12 tháng, t < −2.
Khi một tiêu chí vi phạm: dòng đầu trang ghi rõ.

## I. Sửa mô hình không overfit
- Chỉ sửa khi một tiêu chí H vi phạm hoặc cảnh báo kéo dài. Ánh xạ triệu chứng → tham số theo bảng trong thiết kế (docs hoặc prompt v1 mục 3.7).
- Mọi sửa đổi: kiểm định lại trên đoạn huấn luyện và kiểm định, tính thêm một lần thử cho Deflated Sharpe, ghi phiên bản mới (vX.Y, ngày, lý do) vào changelog công khai.
- Track record hiển thị vạch ranh giới phiên bản. Dự báo cũ giữ nguyên theo phiên bản đã tạo ra nó.
- Bài tổng kết tháng (cấu trúc cố định: kết quả hai rổ và chênh lệch theo (1)(2)(3); cơ chế kiếm tiền và mất tiền; Sổ sai lệch; trạng thái tiêu chí H; có sửa gì và vì sao) sinh tự động, Thịnh duyệt câu chữ trước khi đăng. Việc duyệt chỉ áp dụng cho bài viết, không áp dụng cho Sổ ghi.

# Ràng buộc kỹ thuật
- Không cài hoặc import vnstock, vnai, vnii. Gọi VCI ở nhịp tối đa 1 request/giây, retry, resume, kiểm tra status trong thân JSON.
- Không đăng lại dữ liệu thô (chuỗi giá, khối lượng). Được đăng số suy ra: ước lượng, kết quả rổ, lợi nhuận vượt thị trường, chỉ số lợi nhuận tương đối, thứ hạng, λ̂, đóng góp cơ chế. Sổ ghi CSV là số suy ra, được phép.
- Không commit data/, file thô, *.duckdb, .env. ledger/ và site/public/data/ được commit.
- Mọi hàm tính kết quả, chấm đạt/không đạt, lũy kế, phân rã đều có test trên dữ liệu giả có đáp án biết trước.

# Bước 1: Tầm quý
Thêm tầm 63 phiên: Fama–MacBeth cắt ngang cuối tháng, Newey–West 6 trễ, cùng định nghĩa mức tin cậy (μ̂ hiệu chỉnh, khoảng 80%, xác suất vượt thị trường, hạng A/B/C). Chạy trên đoạn huấn luyện và kiểm định. Không mở lại holdout. Xong khi: results/ có đủ ba tầm tháng, quý, năm.

# Bước 2: Sổ ghi (ledger/, vnq/ledger.py)
Làm đúng mục D, E, F, G, H. Lệnh:
- `python -m vnq form-baskets` (phiên thứ Sáu cuối tháng): hình thành, đóng băng, commit.
- `python -m vnq rank-weekly` (tối thứ Sáu): bảng xếp hạng tuần, đóng băng, commit.
- `python -m vnq score` (mỗi ngày sau `daily`): cập nhật kết quả tạm tính và kết quả đến hạn, lũy kế, Sổ sai lệch, trạng thái tiêu chí H.
Xong khi: test đạt; chạy giả lập 12 tháng trên đoạn kiểm định ra sổ hợp lệ (chỉ để test, xóa sau, không trộn vào sổ thật).

# Bước 3: Website một trang (theo hệ thống thiết kế của website cá nhân)
Trước khi viết giao diện: đọc CLAUDE.md, assets/style.css và mã nguồn Storm atlas, Housing atlas trong bản clone repo buiducthinh4869.github.io (chỉ đọc). Ghi vào PROGRESS.md 10 quy ước trực quan sẽ dùng lại.

## Quy tắc thiết kế (giữ nguyên từ website cá nhân)
HTML/CSS/JS thuần, không build, D3 7.9.0 `defer`, mỗi file JS < 40 KB, `.nojekyll`. Màu paper #faf9f5, ink #23272b, muted #6b6f72, rule #e4e1d8, accent #1f5f7a (chỉ link và điểm làm nổi), accent-soft #c9dbe2; dải ấm `#efe6cf #d3bb8f #c49a62 #ad7a45 #8f5a32 #6b3c26 #45231c`; bộ bốn màu nhóm `#2a6fc0 #d9632e #179a6c #5a4ac4`. Newsreader cho chữ đọc và tiêu đề, Be Vietnam Pro cho nhãn và số (tabular-nums). Không card, đổ bóng, gradient, nhãn viết hoa toàn bộ, không chế độ tối. Cột đọc 40rem; từ 1000px container 72rem với h2 ở rail trái; không cuộn ngang ở 375px. Song ngữ `data-l="en"/"vi"`, số EN 1,234.5 / VI 1.234,5, bảng TX mỗi file, vẽ lại khi `langchange`. Tooltip `.at-tip` với textContent. Mỗi mục: h2 là câu hỏi, `.at-how`, một hình, tối đa hai câu `.hs-take`. Cổng: thứ không qua kiểm định thì xám kèm "chưa thấy khác biệt rõ". Lazy mount. prefers-reduced-motion. Vùng bấm ≥ 40px (44px cảm ứng). Bộ điều khiển thời gian như hai atlas: Play/Pause/Resume, lùi, tiến, về hiện tại, slider giây mỗi bước, From/To.

## Cấu trúc trang (index.html duy nhất; trang cũ redirect về đúng mục)
- Thanh sticky như .at-bar: Tháng/Quý/Năm, ngày dữ liệu, ô tìm mã có gợi ý (.at-combo), chọn ngành. Trạng thái trong hash (#h=month&s=HPG&sec=Banks), replaceState. Hover một mã ở đâu thì sáng ở mọi hình.
- Dòng trạng thái đầu trang: phiên bản mô hình, ngày dữ liệu, hạng A/B/C ba tầm, trạng thái bốn tiêu chí H (vi phạm thì ghi rõ ngay đây).
- Mục 1 "Rổ theo dõi của mô hình, tháng MM/YYYY": rổ đỉnh và rổ đáy cạnh nhau. Trên cùng, dòng tóm tắt mỗi rổ: ước lượng vượt thị trường tháng/quý/năm, khoảng 80%, xác suất vượt thị trường, hạng tầm. Bảng 20 mã mỗi rổ: mã, tên, ngành; μ̂ tháng/quý/năm, mỗi cột có thanh khoảng 80% mảnh; xác suất; rủi ro (biến động 252 phiên, mức sụt giảm tối đa 3 năm, beta); thanh khoản (giá trị khớp trung bình 20 phiên, tỷ đồng); mới vào hay giữ từ kỳ trước. Dưới bảng: mã vừa ra khỏi rổ. Tầm hạng C: cột xám và câu đầu mục nói "Ở tầm X, mô hình chưa cho thấy lợi thế rõ".
- Mục 2 "Kết quả đến nay": đường lũy kế từ ngày ra mắt của chuỗi rổ đỉnh, rổ đáy, chênh lệch, thị trường (vạch ranh giới phiên bản); con số tổng đến hôm nay theo (1)(2)(3); số rổ đạt/tổng theo tầm; tỷ lệ ngoài khoảng 80% cạnh mốc 20%; bảng Sổ ghi đầy đủ (mọi rổ, mới nhất trước, mở một dòng để xem 20 mã và kết quả từng mã, hash, link commit, nút tải CSV); Sổ sai lệch tháng gần nhất kèm phân rã; link bài tổng kết các tháng. Trước ngày ra mắt: ghi rõ "Chưa có rổ nào đến hạn" và hiển thị mục Bản thử.
- Mục 3 "Mô hình xếp các mã ra sao?": beeswarm toàn bộ mã được xếp hạng (x = ước lượng, trục co theo phân vị 1–99; kích thước theo căn bậc hai vốn hóa; màu dải ấm theo thập phân vị; rổ đỉnh và rổ đáy viền đậm; nhãn top và bottom 5 đặt tránh chồng). Hover: card mã, ngành, ước lượng, khoảng, xác suất, ba cơ chế đóng góp lớn nhất. Click: mở mục 6. Play qua các bảng xếp hạng tuần đã đóng băng.
- Mục 4 "Vì sao?": heatmap ngành × nhóm cơ chế (đóng góp trung bình), dải phân kỳ dịu; click hàng lọc mục 3.
- Mục 5 "Cơ chế nào đang có phần bù?": small multiples phần bù lũy kế từng cơ chế, cùng thang, nền nhạt giai đoạn biến động cao, vạch huấn luyện/kiểm định/holdout/live; đường xám nếu không qua cổng; hover đồng bộ mọi ô; Play quét tháng kèm thanh "tháng này cơ chế nào có phần bù dương, âm". Hình thứ hai: streamgraph mua ròng khối ngoại và tự doanh theo ngành.
- Mục 6 "Một mã cụ thể" (#s=<mã>): lợi nhuận tương đối so với thị trường 5 năm (chỉ số 100, không phải giá) với quạt 80% ở cuối; stacked area đóng góp cơ chế theo thời gian; mọi lần mã nằm trong rổ đỉnh/đáy và kết quả; vị trí của mã trên từng đặc trưng (strip mờ của toàn universe).
- Mục 7 "Kiểm định lịch sử": kết quả trên đoạn kiểm định và holdout (ghi rõ là kiểm định lịch sử, không phải kết quả live, không cộng vào mục 2); biểu đồ hiệu chỉnh theo thập phân vị, một ô mỗi tầm; rank IC theo năm; Deflated Sharpe và số cấu hình đã thử.
- Cuối trang, ba khối details: "Phương pháp"; "Nguyên tắc công bố" (nội dung mục A–I bằng lời thường); "Changelog" (phiên bản mô hình, sửa lỗi dữ liệu).

## Quy trình
Làm mục 1 và 2 trước. Playwright chụp 1440px và 375px, đặt cạnh ảnh chụp storms.html mục 2 và housing.html mục 3, tự phê bình theo ba câu: hình có cho thấy điều bảng không cho thấy không; có nhất quán với hai atlas không; có rối không. Sửa, chụp lại, lưu docs/screens/. Rồi làm mục 3–7.

# Bước 4: Tự động hóa
scripts/*.ps1 và Windows Task Scheduler (cho Thịnh xem lệnh schtasks trước khi tạo):
- Mỗi ngày giao dịch, sau giờ có dữ liệu (đã đo ở lần trước): `daily`, `qa`, `score`, `publish`, commit, push.
- Tối thứ Sáu: thêm `rank-weekly`.
- Thứ Sáu cuối tháng: thêm `form-baskets`, cập nhật ước lượng quý và năm, sinh bài tổng kết nháp (chờ Thịnh duyệt).
Nếu một bước lỗi: các bước sau vẫn chạy được thì chạy; ghi lỗi lên dòng trạng thái đầu trang ("Dữ liệu ngày X chưa cập nhật vì ..."), không im lặng.

# Bước 5: Công khai
- Chỉ bật GitHub Pages khi docs/legal/ có bản lưu sự cho phép của Vietcap (ảnh chụp hoặc email). Nếu chưa có: dừng ở đây, báo Thịnh.
- Repo công khai; trước khi push kiểm tra git ls-files không có data/, *.duckdb, .env, file thô; quét chuỗi giống khóa bí mật.
- Ngày ra mắt chính thức = phiên áp dụng đầu tiên của rổ đầu tiên phiên bản 1.0, ghi vào changelog. Mọi thứ trước đó vào mục Bản thử.
- Không tự thêm link vào nav website cá nhân; đề xuất cho Thịnh.

# Dừng lại và hỏi khi
- Muốn đổi bất kỳ định nghĩa nào trong mục A–I, hoặc ngưỡng ở H.
- Kết quả so sánh quy tắc thay rổ (mục C) khác đề xuất.
- Một tính năng cần mở lại holdout hoặc chạy lại mô hình với dữ liệu sau ngày chốt.
- Endpoint VCI đổi, bị chặn, hoặc đòi đăng nhập.
- Bất kỳ thao tác nào ngoài D:\vnquant.

# Kiểm tra (bắt buộc, sau bước 2 và sau bước 3)
Gọi subagent `reviewer` (tạo ~/.claude/agents/reviewer.md nếu chưa có, nội dung ở cuối). Chỉ đưa đúng file cần đối chiếu.
- Sau bước 2: "Bạn không viết code này. Đối chiếu vnq/ledger.py, ledger/, tests/ với mục D–H của prompt. Kiểm tra: dự báo đóng băng không thể bị sửa (hash, commit, không hàm nào ghi đè); định nghĩa đạt/không đạt đúng cho rổ đỉnh, rổ đáy, chênh lệch; lũy kế nối rổ đúng, chi phí và quy tắc trần/sàn đúng; mã hủy niêm yết không bị loại; so với ngành không tính chính mã; kết quả tạm tính và đến hạn tách bạch; không có đường nào ẩn hay trì hoãn kết quả xấu; bản thử tách khỏi kết quả chính thức."
- Sau bước 3: "Bạn không viết code này. Đối chiếu site/ và site/public/data/ với mục A–I và Bước 3 của prompt, cùng CLAUDE.md của website cá nhân. Kiểm tra: mọi con số trên trang khớp JSON, JSON khớp ledger/ và results/; không từ cấm nào (chạy test grep); rổ đáy hiển thị ngang hàng rổ đỉnh; kết quả live và kiểm định lịch sử không trộn; cổng kiểm định giữ nguyên; song ngữ đủ; 375px không cuộn ngang; mỗi file JS < 40 KB; không lỗi console; không đăng dữ liệu thô."
Sửa vấn đề nghiêm trọng rồi mới sang bước sau.

# Báo cáo khi xong
docs/FINAL_REPORT.md, tối đa 2 trang: đã làm gì; trạng thái Sổ ghi (số rổ, ngày ra mắt dự kiến); kết quả ba tầm và hạng; ảnh chụp ở docs/screens/; lịch tự động; điều kiện công khai còn thiếu; kết quả hai lần review; việc còn treo.

---
reviewer.md (~/.claude/agents/reviewer.md):
---
name: reviewer
description: Independent check of econometric and code logic after implementation - sample construction, identification assumptions, clustering, sign and magnitude sanity.
tools: Read, Grep, Glob, Bash
model: opus
---
You did not write this code. Check it against the stated design. List problems ranked by severity with file:line and a concrete fix. Do not edit files.
