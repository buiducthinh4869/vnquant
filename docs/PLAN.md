# vnquant: kế hoạch đã chốt (bản gộp ngày 04/12/2026)

Bản này gộp prompt tổng và hai cập nhật của Thịnh cùng ngày. Khi mâu thuẫn, cập nhật sau thắng. Đọc file này trước khi làm tiếp sau khi phiên bị ngắt.

## Mục tiêu

Website trả lời: tuần này, tháng này, năm nay, cổ phiếu Việt Nam nào có lợi nhuận vượt thị trường kỳ vọng cao nhất, bao nhiêu, tin cậy bao nhiêu. Mục tiêu thứ hai: biết dự báo sai ở cơ chế nào để chỉnh tham số nào. Mọi con số truy ngược được về một tham số hoặc một cơ chế.

Ba tầng:
1. Fama–MacBeth tuyến tính μ̂_i = Σ_k λ_k z_{k,i}. Mô hình duy nhất ra dự báo.
2. Sự kiện (causal forest): cộng τ̂(x_i) cho mã trong cửa sổ sự kiện.
3. LightGBM đối chứng, chỉ chẩn đoán. Thắng tầng 1 thì dùng SHAP tìm tương tác, đề xuất số hạng có cơ chế. Không tự đưa vào tầng 1.

Nguồn: endpoint công khai trading.vietcap.com.vn (docs/vci_feasibility.md). Không DNSE, không vnstock.

## Pháp lý (cập nhật 2, thay mọi bản trước)

- Vietcap đã cho phép dùng cho mục đích phi thương mại (theo Thịnh). Bản lưu sẽ ở docs/legal/. Chép ngày, kênh, người trả lời, nguyên văn, điều kiện vào docs/legal.md.
- Chưa có file trong docs/legal/: vẫn làm giai đoạn 1 đến 5, KHÔNG bật GitHub Pages.
- Khi công khai: không quảng cáo, không thu phí, không affiliate, không link mở tài khoản. Không đăng dữ liệu thô (không chuỗi giá, không CSV, không API). Chỉ đăng số suy ra.
- Chân mọi trang: "Dữ liệu gốc: Vietcap, dùng với sự cho phép cho mục đích phi thương mại." và "Nội dung chỉ phục vụ nghiên cứu, không phải khuyến nghị đầu tư." (song ngữ).
- Tải hàng loạt 1 request/giây, chạy hằng ngày ngoài giờ giao dịch.
- Repo vnquant công khai được nếu git ls-files không chứa data/, file thô, *.duckdb, .env. Site ở https://buiducthinh4869.github.io/vnquant/, đường dẫn tương đối.
- Đề xuất, KHÔNG tự làm: thêm link vnquant vào nav website cá nhân. Chỉ làm khi Thịnh đồng ý và đã được công khai.

## Ràng buộc chung

- Không cài hoặc import vnstock, vnai, vnii.
- Chỉ gọi endpoint đọc công khai. Tối đa 1 request/giây khi tải hàng loạt. Retry có backoff. Resume. Kiểm tra HTTP status và `status`/`code` trong thân JSON.
- Không xóa, không ghi đè dữ liệu gốc. Thô lưu jsonl.gz trước khi chuẩn hóa.
- Mọi bảng theo thời điểm: ngày sự kiện, known_date, fetched_at. Không đặc trưng nào dùng thông tin sau known_date.
- Không commit dữ liệu thô, DuckDB, .env.
- Python 3.12, D:\vnquant\.venv. Ghi phiên bản vào requirements.txt.
- Code trong vnq/ (thay khung DNSE; giữ ý tưởng lưu thô, refetch khi giá điều chỉnh đổi, qa). Test trong tests/. Mọi hàm đặc trưng và kiểm định có test trên dữ liệu giả có đáp án.
- Văn bản tiếng Việt: câu ngắn, một ý một câu; không tính từ mạnh; không ngoặc kép để nhấn mạnh; không gạch ngang dài chèn ý; dùng "phù hợp với", "ước lượng cho thấy"; không "chứng minh", "khẳng định".
- Cập nhật docs/PROGRESS.md sau mỗi bước.

## Giai đoạn 1: Dữ liệu

1.1 vnq/vci.py. Endpoint:
- GET /api/price/symbols/getAll. Universe = type STOCK, board HSX, HNX, UPCOM, DELISTED.
- GET /api/iq-insight-service/v1/company/{mã}/price-history?timeFrame=ONE_DAY&page=&size=1000: nguồn giá chính.
- POST /api/chart/OHLCChart/gap-chart: CHỈ chỉ số (VNINDEX, HNXIndex, HNXUpcomIndex) và kiểm tra chéo. Một mã mỗi request.
- {IQ}/company/{mã}/proprietary-history, /insider-transaction, /financial-statement?section=INCOME_STATEMENT|BALANCE_SHEET|CASH_FLOW, /statistics-financial, {IQ}/events?ticker=&fromDate=&toDate=&eventCode=DIV,ISS, {IQ}/company/{mã}.
- POST /api/price/symbols/getList: snapshot trong ngày, tối đa 100 mã/lần.

1.2 Tải đủ 1.517 mã niêm yết + 241 DELISTED: giá, tự doanh, nội bộ, BCTC, chỉ số tài chính, sự kiện, hồ sơ. Chạy nền, resume, log. Pilot 20 mã trước (VN30 + 5 UPCOM thanh khoản thấp + 5 DELISTED), qua QA rồi chạy toàn bộ. Xong khi mọi mã có file hoặc dòng lỗi có lý do trong data/logs/.

1.3 Làm sạch (spec đã chốt, không tự đổi):
- Cắt mọi dòng sau phiên khớp lệnh cuối (totalMatchVolume > 0) của mã DELISTED.
- Mã đang niêm yết, ngày không khớp: giữ dòng, no_trade = 1, lợi nhuận = 0, không dùng tính ILLIQ.
- Lợi nhuận từ closePriceAdjusted. Gắn cờ (không xóa) ngày |r| vượt biên độ sàn tại thời điểm đó mà không có sự kiện trong ±3 phiên. Biên độ theo sàn và thời kỳ (HOSE 7% hiện tại; HNX 10%; UPCOM 15%); tự tra lịch sử thay đổi biên độ, ghi nguồn. Ngày quyền mua (ISS có chữ Quyền mua) gắn cờ riêng.
- Lợi nhuận tháng hủy niêm yết tính theo giá khớp cuối.
- Không dùng accumulatedValue của gap-chart, không dùng averagePrice làm giá bình quân khớp.
- BCTC: known_date = max(publicDate, createDate, updateDate) + 1 phiên. Ghi rõ là quy tắc thận trọng, vẫn còn rủi ro.

1.4 data/vnquant.duckdb, view trên parquet: instruments, prices_daily, index_daily, foreign_daily (trong prices), prop_daily, insider, events, fs_quarterly, fs_annual. `python -m vnq qa` sinh data/logs/qa_YYYYMMDD.md: ngày thiếu so với lịch; giá ≤ 0, high < low, close ngoài [low, high]; vi phạm biên độ; tỷ lệ khối ngoại = 0 cạnh foreignAvailablePercentage ≈ 0; số mã theo năm, tách niêm yết và DELISTED.

1.5 `python -m vnq daily`: phiên mới nhất mọi mã, chụp getList, price-history 30 phiên gần nhất (phát hiện điều chỉnh hồi tố), BCTC mới. Lưu theo ngày chụp. Đo giờ price-history có phiên mới (15:30, 17:00, 18:30, 20:00) rồi đặt giờ chạy.

1.6 Điều khoản: xong (docs/legal.md).

Reviewer cuối giai đoạn 1: "Bạn không viết code này. Đối chiếu vnq/vci.py, vnq/clean.py, vnq/db.py, tests/ và qa mới nhất với Giai đoạn 1. Kiểm tra: nhịp gọi và retry; lỗi trong HTTP 200; cắt dòng giả DELISTED; timezone, không lệch ngày; known_date BCTC; không vnstock/vnai."

## Giai đoạn 2: Đặc trưng (vnq/features.py)

Đặc trưng tại t chỉ dùng thông tin known_date ≤ t. Chuẩn hóa: thứ hạng cắt ngang mỗi kỳ về [−0,5; 0,5]. Lợi nhuận vượt = r_i − r_m, r_m tự tính theo trọng số vốn hóa đầu kỳ trên universe đủ thanh khoản. VNINDEX chỉ đối chiếu.

| Mã | Cách tính | Cơ chế | Dấu |
|---|---|---|---|
| MOM | r từ t−252 đến t−21 | Phản ứng chậm | + |
| REV | r 21 phiên (tuần: 5) | Phần bù cung cấp thanh khoản | − |
| ILLIQ | TB \|r\| / totalMatchValue (đồng), 63 phiên, bỏ no_trade | Phần bù thanh khoản; dùng giá trị không dùng khối lượng | + |
| SIZE | log(giá gốc × totalShares), fallback marketCap | Rủi ro, thông tin | − |
| BETA | 252 phiên với r_m, co về 1 (Vasicek) | Rủi ro hệ thống | 0 |
| MAX | r ngày cao nhất 21 phiên | Cầu xổ số | − |
| LIMIT | Số phiên đóng ở trần − số phiên ở sàn, 21 phiên | Biên độ chặn cầu | 0 |
| FFLOW | Σ foreignNetValueTotal 20 phiên / vốn hóa | Cầu có thông tin | + |
| ROOM | foreignAvailablePercentage; ROOMFULL (< 1%) | Ràng buộc cầu | 0 |
| PROP | Mua ròng tự doanh 20 phiên / vốn hóa, từ 2019 | Tự doanh có thông tin | + |
| BM, EP, ROE, INV, ACC | BCTC theo known_date, từ 2018 | q-factor | +,+,+,−,− |

Trạng thái s_t: σ_m 21 phiên (z-score cửa sổ mở rộng) và xu hướng (trên/dưới MA200). Thiếu dữ liệu: điền 0, thêm biến chỉ báo thiếu. Xong khi test dữ liệu giả đúng và có báo cáo độ phủ theo năm.

## Giai đoạn 3: Mô hình (vnq/model/)

| Tầm | Biến phụ thuộc | Cắt ngang | SE |
|---|---|---|---|
| Tuần | r vượt 5 phiên tới | Thứ Sáu | NW 4 |
| Tháng | 21 phiên tới | Cuối tháng | NW 4 |
| Năm | 252 phiên tới, chồng lấn | Cuối tháng | NW 12 |

3.2 Tầng 1: universe đủ thanh khoản = trung vị giá trị khớp 20 phiên ≥ 1 tỷ đồng và ≥ 120 phiên lịch sử. λ_k = w·EWMA_h(λ̂_k) + (1−w)·λ_k^prior. λ^prior = dấu tiên nghiệm × trung vị |λ̂| của các đặc trưng cùng dấu trong tài liệu; không có tiên nghiệm thì 0. Mặc định h = 36 tháng (tuần 156 tuần), w = 0,5. Tùy chọn λ_k = λ⁰ + λ¹ s_t, chỉ bật khi tương tác t > 2 trên đoạn huấn luyện. Thêm đặc trưng mới chỉ khi t FM > 3.

3.3 Tầng 2: sự kiện bị đưa vào danh sách không đủ điều kiện ký quỹ (HOSE, HNX, PDF theo quý). Xử lý: bị cắt vì LNST âm; đối chứng: lãi nhẹ gần 0. CAR [+1, +20] từ giá mở cửa phiên sau công bố. Điều kiện: SIZE, ILLIQ, sở hữu nước ngoài, MAX. CausalForestDML, honesty. Kiểm định BLP, RATE/TOC, placebo. Hiệu chỉnh thất bại thì chỉ dùng ATE. Không có danh sách đủ 3 năm trong 2 giờ: KHÔNG thay sự kiện khác; ghi PROGRESS, để trống tầng 2 trên web, nêu sự kiện thay thế (cổ tức tiền, cổ phiếu thưởng, giao dịch nội bộ) trong báo cáo cuối.

3.4 Tầng 3: LightGBM cùng đặc trưng, cùng walk-forward, so rank IC theo năm. Thắng liên tục thì SHAP interaction, 3 tương tác lớn nhất kèm cơ chế, ghi docs/diagnostics.md.

3.5 Chia mẫu (BẮT BUỘC):
| Đoạn | Giai đoạn | Dùng để |
|---|---|---|
| Huấn luyện | Đầu → 12/2019 | Ước lượng |
| Kiểm định | 2020–2022 | Chỉnh h, w, λ¹, N, M |
| Holdout | 01/2023 → 11/2026 | Mở MỘT lần |
| Live | Từ 12/2026 | Dự báo đóng băng có timestamp |
Walk-forward cửa sổ mở rộng. Mọi cấu hình ghi results/experiments.jsonl (dùng cho Deflated Sharpe). Hàm đánh giá từ chối ngày ≥ 2023-01-01 trừ khi có `--open-holdout`; chỉ chạy một lần ở 3.7 sau khi results/final_config.json đã commit. Thiên lệch sống sót: so λ̂ 2022–2023 giữa toàn bộ mã và chỉ mã còn niêm yết, ghi docs/survivorship.md.

3.6 Chỉ số: rank IC TB + t NW; λ̂ FM; chênh quintile; Patton–Timmermann tự viết bằng bootstrap, có test. Danh mục: N = 20, bằng trọng số, chỉ mua, vùng giữ M = 40. Phí 0,15% mỗi chiều, thuế bán 0,1%, khớp giá mở cửa phiên sau. Không mua nếu mở cửa ở trần, không bán nếu ở sàn. Turnover, max drawdown, Sharpe, Deflated Sharpe. Hiệu chỉnh: hồi quy r thực lên μ̂ ngoài mẫu.

3.7 Mở holdout một lần, results/holdout_report.md, kết quả xấu ghi nguyên. Phân rã: r^p − μ̂^p = Σ_k (λ^thực − λ^dùng)·z̄^p_k + sự kiện + riêng lẻ − chi phí, bảng theo tháng. Bảng triệu chứng → tham số: dốc < 1 → giảm w, tăng h; λ thực âm 12 tháng t < −2 → xét λ¹, vẫn sai thì loại; IC tốt danh mục kém → nới M, nâng ngưỡng thanh khoản; mã chọn hay ở trần → sửa giả định khớp, cân nhắc bỏ LIMIT; LightGBM thắng liên tục → tìm tương tác; CF hiệu chỉnh hỏng → chỉ ATE; sai số dồn vào riêng lẻ → thiếu cơ chế. Tự sinh mục Đề xuất điều chỉnh mỗi tháng.

3.8 Mức tin cậy, chỉ từ sai số ngoài mẫu: (1) μ̂ × dốc hiệu chỉnh; (2) khoảng 80% = phân vị 10%, 90% của (thực − dự báo) theo thập phân vị μ̂; (3) xác suất vượt thị trường = isotonic. Mức mô hình A/B/C theo rank IC 24 tháng: A: IC > 0,05 và t > 2; B: IC > 0,02; C: còn lại.

Reviewer cuối giai đoạn 3: "Bạn không viết code này. Đối chiếu vnq/features.py, vnq/model/ và results/ với Giai đoạn 2–3. Kiểm tra: không đặc trưng nào dùng thông tin sau known_date (dịch dữ liệu tương lai xem đặc trưng có đổi không); lợi nhuận vượt và r_m đúng; NW đúng số trễ; FM đúng; holdout không bị chạm trước 3.7 (experiments.jsonl, git log); chi phí và trần/sàn; mức tin cậy chỉ dùng sai số ngoài mẫu; dấu và độ lớn λ̂ hợp lý."

## Giai đoạn 4: JSON cho web

`python -m vnq publish` sinh site/data/*.json (chỉ số suy ra): forecasts_{week,month,year}.json (ngày dự báo, ngày dữ liệu, top 30: mã, tên, ngành, μ̂ hiệu chỉnh, khoảng 80%, xác suất, đóng góp cơ chế, mức tin cậy mô hình); stock/{mã}.json (ba tầm, đóng góp, z_k thứ hạng, lịch sử dự báo đóng băng và thực tế); mechanisms.json; track_record.json. Đóng băng: results/frozen/{tầm}/{ngày}.json kèm SHA-256, commit.

## Giai đoạn 5: Website (cập nhật 1, thay phần Công nghệ và Thiết kế)

Cùng hệ thống thiết kế với website cá nhân. Clone https://github.com/buiducthinh4869/buiducthinh4869.github.io (chỉ đọc). Đọc CLAUDE.md (Design rules, Bilingual rule, Housing atlas, Storm atlas), assets/style.css, housing.html, assets/housing_core.js, assets/housing_charts.js. Làm đúng quy ước:
- HTML, CSS, JS thuần. Không build, không framework. D3 7.9.0, script defer. Mỗi file JS < 40 KB. Có .nojekyll.
- Màu: paper #faf9f5, ink #23272b, muted #6b6f72, rule #e4e1d8, accent #1f5f7a (chỉ link và điểm nổi), accent-soft #c9dbe2. Không chế độ tối. Thang tăng/giảm và tuần tự tự thiết kế cùng tông ấm như dải giá Housing atlas; kiểm tra tương phản, mù màu; luôn kèm +/−.
- Chữ: Newsreader cho đọc và tiêu đề; Be Vietnam Pro cho nav, nhãn, meta, số (tabular-nums). Cùng link Google Fonts như index.html.
- Không card, bóng, gradient, chữ hoa toàn bộ, trang trí. Dấu isobar (assets/mark.svg) chỉ dùng nếu Thịnh đồng ý.
- Cột đọc 40rem. Breakpoint 1000px: dưới là một cột; từ 1000px container 72rem, h2 ở rail trái, nội dung cột phải như trang Research. Không cuộn ngang ở 375px. Đoạn văn căn đều có gạch nối; nhãn, chú thích, bảng căn trái.
- Song ngữ: mọi chữ có `<span data-l="en">` và `<span data-l="vi" lang="vi">`, nút EN/VI như assets/site.js. Số EN 1,234.5 / VI 1.234,5. Mỗi file JS có bảng TX hai ngữ, vẽ lại khi `langchange`.
- Mỗi mục kiểu atlas: h2 là câu hỏi; một dòng cách đọc (.at-how); một hình; tối đa 1–2 câu kết luận (.hs-take). Không bảng hồi quy, SE, tên kiểm định trên trang chính; để trong Phương pháp (details).
- Cổng kết quả: số không qua kiểm định (|t| < 2, mức C, CF hỏng) hiển thị xám với "chưa thấy khác biệt rõ" / "no clear difference yet". Không ẩn, không tô như kết quả thật.
- Câu chữ khớp bằng chứng ("thường cao hơn khoảng X%", "phù hợp với"; không "chứng minh", "làm tăng", "gây ra").
- Tooltip .at-tip với textContent. prefers-reduced-motion. Vùng bấm ≥ 40px (44px cảm ứng).
- Viết site/CLAUDE.md cùng định dạng CLAUDE.md website cá nhân.
- Trang: Trang chủ (Tuần/Tháng/Năm), Mã cổ phiếu, Cơ chế, Độ tin cậy, Phương pháp. Chân trang hai dòng ở mục Pháp lý.
- Quy trình: trang chủ trước; Playwright 1440px và 375px cạnh ảnh housing.html; sửa tới khi cùng một nhà; rồi các trang khác. Chạy local `python -m http.server` trong site/.
Reviewer cuối giai đoạn 5: "Bạn không viết code này. Đối chiếu site/ và site/data với Giai đoạn 4–5. Kiểm tra: mọi số trên trang khớp JSON; JSON khớp results/; không chuỗi giá thô; câu chữ đúng quy tắc; tương phản, bàn phím; repo không dữ liệu thô hay bí mật; giao diện khớp CLAUDE.md website cá nhân (màu, chữ, không trang trí, song ngữ đủ, 375px không cuộn ngang)."

## Giai đoạn 6: GitHub và tự động

- Repo vnquant trên GitHub bằng gh. Trước push: git ls-files không có data/, .env, *.duckdb, file thô; quét chuỗi giống khóa.
- Actions: chỉ build/deploy site từ dữ liệu đã commit, không thu thập. Chưa có file docs/legal/: không bật Pages.
- Task Scheduler (scripts/*.ps1): hằng ngày (giờ đo ở 1.5, T2–T6) `vnq daily` + `vnq qa`; thứ Sáu thêm dự báo tuần, publish, commit, push; phiên cuối tháng: dự báo tháng và năm, cập nhật λ̂, phân rã, đề xuất, publish, push. Cho Thịnh xem lệnh schtasks trước khi tạo.

## Dừng và hỏi khi

- Đăng nhập, token, captcha; 403/429 ở 1 request/giây.
- Kết quả kiểm định trái mạnh thiết kế (hầu hết λ̂ ngược dấu).
- Muốn đổi spec đã chốt hoặc bảng chia mẫu.
- Cần quyền ngoài D:\vnquant, hoặc sắp mở holdout khi final_config.json chưa commit.

## Báo cáo cuối

docs/FINAL_REPORT.md, ≤ 2 trang: dữ liệu (số mã, năm, dung lượng); kiểm định và holdout theo tầm; cơ chế có/không bằng chứng; tầng 2; link web; lịch tự động; việc treo; ba lần review.
