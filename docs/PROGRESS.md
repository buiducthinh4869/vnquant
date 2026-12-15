# Tiến độ vnquant

Kế hoạch đầy đủ (đã gộp các cập nhật): docs/PLAN.md. Đọc file đó trước khi làm tiếp.

## Trạng thái hiện tại (04/12/2026, 17:20)

Giai đoạn 1: đang tải toàn bộ (nền). Giai đoạn 3–6: code xong, có test, chạy thử trên dữ liệu một phần. Chờ dữ liệu đủ để chạy thật.

## Quyết định đã có

- Pháp lý: Thịnh báo Vietcap cho phép dùng phi thương mại. docs/legal/ chưa có file, nên chưa bật GitHub Pages. Chi tiết: docs/legal.md.
- Thiết kế web: theo hệ thống của website cá nhân (docs/PLAN.md, Giai đoạn 5).
- Code khung DNSE (client.py, jobs.py, test cũ, workflow daily.yml commit dữ liệu) chuyển vào _attic_dnse/ (gitignore), không xóa.
- git init cục bộ, chưa commit, chưa có remote.

## Giai đoạn 1: đã làm

| File | Nội dung |
|---|---|
| vnq/config.py | Đường dẫn, múi giờ VN |
| vnq/vci.py | Client: 1 request/giây, retry backoff, lỗi trong HTTP 200 (status/code), 401/403/429 dừng ngay, tách trang khi có dòng hỏng |
| vnq/rawstore.py | Lưu thô jsonl.gz, ghi nguyên tử, không ghi đè, resume |
| vnq/fetch.py | Backfill theo dataset, log lỗi có lý do (data/logs/fetch_errors.jsonl), dòng bỏ qua (skipped_rows.jsonl) |
| vnq/normalize.py | Thô -> data/parquet/*.parquet |
| vnq/clean.py | Spec 1.3: cắt DELISTED, no_trade, ret, biên độ, cờ, known_date BCTC |
| vnq/db.py | prices_daily, calendar, fs_*_pit + view DuckDB |
| vnq/qa.py | data/logs/qa_YYYYMMDD.md |
| vnq/daily.py | Chụp hằng ngày, phát hiện điều chỉnh hồi tố, đo giờ |
| tests/test_vci.py, tests/test_clean.py | 38 test, đều qua |

## Phát hiện trong lúc làm

- price-history: một số dòng làm máy chủ trả lỗi 500 cho cả trang (ACB dòng 4398 và 4400). Client chia trang 1000 -> 100 -> 10 -> 1 để chỉ bỏ đúng dòng hỏng, ghi log.
- Biên độ lịch sử: web chỉ xác nhận mức hiện hành (HOSE 7%, HNX 10%, UPCoM 15% từ 01/07/2015). Lịch sử lấy từ dữ liệu: biên độ mỗi ngày = max(biên độ của mã đó, biên độ phổ biến của sàn ngày đó), làm tròn 1%. Lý do: giá trần làm tròn xuống theo bước giá (FPT 26/03/2008 trần cho 4,04%, biên độ thật 5%), HOSE 2008 đổi biên độ giữa tháng.
- Tên trường BCTC: endpoint `{IQ}/company/{mã}/financial-statement/metrics`. Trường chung cho mọi loại doanh nghiệp: bsa53 tổng tài sản, bsa78 vốn chủ sở hữu, isa20 LNST, isa22 LNST thuộc công ty mẹ, cfa18 dòng tiền kinh doanh.
- Đo giờ cập nhật: scripts/timing_today.py chạy nền, ghi data/logs/timing.jsonl lúc 11:55, 15:30, 17:00, 18:30, 20:00.

## Cập nhật 12:10

- Pilot 42 mã x 9 dataset: không lỗi. QA pilot: data/logs/qa_20261204.md.
- Sửa sau QA pilot:
  - ACB không có giá điều chỉnh trước 30/11/2017 (nguồn trả 0). Ngày thiếu giá điều chỉnh dùng close/ref - 1 (ret_src = "ref").
  - Khoảng trống > 250 phiên giữa hai phiên khớp (mã dùng lại, như VHM 2018): ret = NaN, flag_gap = 1.
  - Bỏ nến của ngày tải nếu tải trước 15:00 (phiên chưa xong).
- Đang chạy nền: `python -m vnq backfill --run backfill_20261204` (bắt đầu 11:55, ước tính xong khoảng 19:00). Log: data/logs/backfill_20261204.log.
- Đã viết (có test): vnq/features.py, vnq/model/{lock,stats,targets,fm,backtest,calib,gbm,cli,report}.py. 61 test qua.
- Chạy thử đánh giá một cấu hình trên 142 mã: khoảng 9 giây. Không ghi vào experiments.jsonl (để số lần thử tính DSR chỉ gồm lần chạy trên dữ liệu đủ).
- Tầng 2: không ước lượng lúc này. Danh sách cắt margin của HOSE chỉ có từ 2022, phần lớn thuộc holdout. Chi tiết: docs/tier2_margin.md.
- Thiên lệch sống sót: kế hoạch ghi so 2022–2023; 2023 thuộc holdout, nên trước holdout chỉ so 2020–2022.
- Chuỗi normalize -> db -> features -> model prep -> model fm chạy được trên dữ liệu một phần.

## Quy tắc chọn cấu hình (ghi trước khi chạy lưới)

- (h, w, có λ¹ hay không): chọn theo rank IC trung bình đoạn kiểm định 2020–2022, riêng từng tầm.
- (N, M): chọn theo Sharpe lợi nhuận vượt sau chi phí đoạn kiểm định, tầm tháng; áp dụng cho cả ba tầm.
- Lưới: h ∈ {1/3, 1, 5/3} × mặc định; w ∈ {0,25; 0,5; 0,75}; λ¹ bật/tắt (chỉ khi có tương tác |t| > 2); (N, M) ∈ {(20,40), (20,20), (20,60), (30,60), (10,20)}.
- Mọi cấu hình ghi vào results/experiments.jsonl và tính vào Deflated Sharpe.

## Cập nhật 17:00

- Tải nền bị dừng lúc 12:24 khi phiên làm việc trước kết thúc (471 mã đã có giá). Chạy lại 16:10, resume từ mã 472; dữ liệu cũ không bị ghi đè.
- Thêm nhịp chung giữa các tiến trình (data/logs/.vci_gate): tải nền và đo giờ chạy cùng lúc vẫn tổng cộng tối đa 1 request/giây. Đã thử: 2 client, khoảng cách 1,00 giây.
- Mô hình: kỳ mà một tín hiệu thiếu ở mọi mã (BCTC trước khi có dữ liệu) để λ̂ = NaN, không phải 0. Có test.
- Holdout: lock ghi kind = open một lần; dự báo thực sau đó ghi kind = reuse; `model holdout` từ chối chạy lần hai.
- Website (site/): 5 trang (Dự báo, Mã cổ phiếu, Cơ chế, Độ tin cậy, Phương pháp), song ngữ, đúng hệ thiết kế website cá nhân; ảnh 1440 và 375 px không lỗi console, không cuộn ngang. site/CLAUDE.md ghi quy ước. Số trên web hiện là bản thử (status dev) từ khoảng 140 mã.
- Màu tăng/giảm: nâu #9a5b2c (+), xám xanh #4e6876 (−), xám #b9b5ac cho kết quả chưa qua kiểm định. Đã chạy bộ kiểm tra màu: tương phản và phân biệt khi mù màu đạt; xám xanh dưới ngưỡng độ bão hòa, chấp nhận vì luôn kèm dấu +/− và vị trí so với 0.
- `vnq publish` (site/data/*.json), `vnq cycle` (việc hằng ngày, có test lịch tuần/tháng), scripts/vnq_cycle.ps1 (Task Scheduler, chưa tạo task).
- requirements.txt ghim phiên bản; README viết lại theo VCI.
- Phát hiện trên dữ liệu một phần (chưa kết luận): biến động tháng trước (REV) có λ̂ dương (tiếp diễn), ngược dấu kỳ vọng (đảo chiều); trang Cơ chế để xám theo đúng cổng.
- 68 test qua.

## Reviewer giai đoạn 1 (17:00) và cách sửa

Reviewer độc lập (không viết code) đọc vci, clean, db, normalize, fetch, qa, tests. 3 lỗi nghiêm trọng, đã sửa, có test:

1. Ngày tạo/cập nhật BCTC có bốn định dạng (0 đến 3 chữ số phần giây lẻ). pandas đoán theo dòng đầu và biến các dòng khác thành rỗng, nên known_date có thể sớm hơn quy tắc (HDB 2020Q2 sớm 1.625 ngày). Sửa: đọc theo ISO8601.
2. Mất mạng hoặc HTTP 5xx bị coi là dòng hỏng: client chia trang và ghi file như đủ. Sửa: chỉ lỗi 500 trong thân JSON (HTTP 200) mới chia trang; mất mạng, HTTP 5xx, thân không phải JSON thì báo lỗi, không ghi file, lần resume sau tải lại. Kiểm tra log tải: 0 lỗi, 9 dòng bỏ qua đều là lỗi trong thân (PCB, STB, ACB), không có dấu hiệu mất mạng.
3. Chọn lần tải theo tên (pilot_ > daily_ theo chữ cái), nên BCTC chụp hằng ngày của 42 mã pilot không bao giờ được dùng. Sửa: thứ tự theo thời điểm ghi file.

Lỗi nhỏ đã sửa: mã mới niêm yết sau backfill được tải đủ lịch sử trong `daily`; cờ vi phạm biên độ cần cả lợi suất điều chỉnh lẫn biến động thô vượt biên độ (trước đó khoảng 97% cờ do làm tròn giá điều chỉnh); phản hồi bị cắt giữa chừng được thử lại; HTTP 200 có status khác 200 hoặc successful = false là lỗi, đường dẫn IQ bắt buộc có phong bì; QA nêu mã có file giá rỗng; sự kiện và giao dịch nội bộ có known_date = phiên sau ngày công bố (bảng events_pit, insider_pit), tự doanh known_date = ngày giao dịch (công bố sau giờ đóng cửa); ratios đánh dấu pit = False, không dùng làm đặc trưng; nhịp chung chờ tối đa một nhịp (đồng hồ lùi), cộng 0,05 giây bù sai lệch gửi; lỗi đọc/ghi tệp nhịp báo VciError; ghi file thô dùng tệp tạm riêng mỗi tiến trình và os.link (không bao giờ ghi đè); `daily` chạy trước 15:00 có tên run riêng.

Giữ nguyên, ghi lý do: lịch sử biên độ suy từ giá trần/sàn mỗi ngày, không từ bảng có nguồn (đã ghi ở trên). 80 test qua.

## Cập nhật 18:00 (tạm dừng theo yêu cầu)

- Bản web demo (status dev) từ 1.710 mã có giá; 235 mã được xếp hạng; BCTC mới có 42 mã nên nhóm cơ bản chưa có ý nghĩa. Ảnh: site/_shots/demo_*.png. Chỉ xem trên máy (127.0.0.1:8765).
- normalize giá chạy song song (8 tiến trình) và lưu sẵn bảng đọc của từng file thô ở data/cache/ (sinh lại được). Thời gian 15 phút -> 2 phút; kết quả giống bản cũ (so 44 mã). Toàn chuỗi normalize -> publish: 15 phút.
- Đo giờ: 17:00 chưa có phiên 04/12. Chờ 18:30, 20:00.
- Tải nền vẫn chạy (sau giá: sự kiện, BCTC, tự doanh...).

## Cập nhật 18:30: reviewer web (bản demo) và cách sửa

- Lần làm việc trước kết thúc lúc 17:56 làm dừng tải nền; chạy lại 18:10, resume từ events 950.
- Reviewer giao diện (viz-reviewer) trên bản demo: 10 điểm. Đã sửa:
  - Độ tin cậy: thanh mức khớp và đường danh mục theo cổng (mức A/B mới có màu); câu danh mục thêm "chưa thấy khác biệt rõ" khi chưa qua; tầm có t ≤ −2 ghi "thấp hơn 0 rõ: thứ hạng thường ngược chiều"; ghi chú lần thử 2023–2026 chưa mở; thanh và điểm cuối năm nhận focus bàn phím.
  - Trang chủ, phần đóng góp: tách "chung cho mọi mã" (hằng số) và "thiếu dữ liệu" (chỉ báo miss_) khỏi bốn nhóm, nên các thanh cộng đúng bằng dự báo (có test); câu chính chọn nhóm cộng nhiều nhất theo giá trị có dấu. Trước đó thanh khối ngoại/tự doanh và cơ bản phần lớn là phần thiếu dữ liệu.
  - Dòng "Bản thử" nằm trong khối hs-meta, không phá bố cục đầu trang.
  - Cơ chế: tín hiệu chưa có số 2010–2019 không vẽ chấm, ghi "chưa có dữ liệu"; ở 375 px cột nhãn hẹp hơn, 3 vạch trục, nhãn dài được cắt có dấu ….
  - Mã cổ phiếu: câu tầm ghi rõ tầm tháng; phần lịch sử giải thích vì sao chưa có (36 tháng gần nhất thuộc holdout).
  - Hàng biểu đồ ≥ 44 px trên màn hình cảm ứng; tooltip không tắt khi Tab cuộn trang; bỏ dòng trống trong tooltip; bỏ vnq_core.js nạp hai lần.
- Còn lại, chờ dữ liệu đủ: ngành trống ở phần lớn mã (bảng company tải sau); khả năng vượt thị trường 47–48% với dự báo dương là đúng theo hiệu chỉnh khi mô hình mức C.

## Cập nhật 18:50: bỏ bản demo, hoàn thiện web chính, thêm trường dữ liệu

Thịnh chọn thêm cả bốn nhóm trường (định giá và sinh lời; thanh khoản và khối ngoại; ngành và so sánh ngành; sự kiện doanh nghiệp) và một trang Bảng mã.
- vnq/profile.py (có test, tests/test_profile.py): P/E, P/B, ROE, ROA, biên lợi nhuận, tăng trưởng doanh thu và lợi nhuận 4 quý so cùng kỳ (quý mới nhất có known_date <= ngày dữ liệu, tối đa 2 năm); vốn hóa, giá trị khớp trung bình 20 phiên, room ngoại còn lại, sở hữu nước ngoài, khối ngoại và tự doanh mua ròng 20 phiên; sự kiện (GDKHQ từ 90 ngày trước, chỉ sự kiện đã công bố).
- Ngành: mã ICB cấp 2 trong danh sách mã của nguồn (đủ cho mọi mã, không cần chờ bảng company). Tên tiếng Anh bỏ hậu tố "Joint Stock Company".
- publish: screener.json (1.349 mã niêm yết có giao dịch 20 phiên), stock/{mã}.json cho mọi mã đó (mã không xếp hạng có hồ sơ, không có dự báo), by_sector.
- Web: trang Bảng mã (screener.html, vnq_screen.js; lọc, sắp xếp, 3 nhóm cột); trang mã thêm mục 2 (định giá, giao dịch) và 3 (sự kiện); trang chủ thêm mục 3 (dự báo tháng trung bình theo ngành); thanh điều hướng 6 mục; Phương pháp thêm đoạn về các trường mô tả. site/CLAUDE.md cập nhật hợp đồng dữ liệu.
- Tải nền chạy lại theo thứ tự cần cho mô hình: BCTC (3 phần), company, prop, rồi insider, ratios.
- Đo thời gian: một cấu hình 6–30 giây theo tầm; cả lưới khoảng 15 phút.
- 86 test qua.

## Cập nhật 19:25 (tạm dừng theo yêu cầu)

- 19:03 máy thiếu RAM, Claude Code dừng mọi tác vụ nền; Thịnh chọn chạy lại phần tải và chuỗi xử lý. normalize hạ xuống 4 tiến trình.
- Đang chạy nền: tải (thứ tự fs_balance, fs_cashflow, prop, insider, company, ratios; dự kiến phần mô hình cần xong khoảng 20:50) và lệnh chờ: khi log có "insider [" thì chạy scripts/full_run.sh (normalize ... gbm, dừng trước model final; log data/logs/full_run.txt).
- Chưa chạy lại: máy chủ web cục bộ, đo giờ (đến 18:30 nguồn chưa có phiên 04/12; đo lại sáng 05/12).
- Việc sau full_run: đọc results/validation_report.md; nếu không trái mạnh thiết kế: model final, commit final_config.json, model holdout --open-holdout, publish, reviewer giai đoạn 3 và 5.

## Việc tiếp theo

1. Tải xong (dự kiến 21:30–22:00): normalize, db, qa toàn bộ; reviewer giai đoạn 1; features; model prep, fm, grid, grid_nm, report, survivorship, gbm.
2. Ghi final_config.json, commit, mở holdout một lần, holdout_report.md; reviewer giai đoạn 3.
3. publish thật; reviewer giai đoạn 5.
4. Chọn giờ chạy hằng ngày từ data/logs/timing.jsonl; cho Thịnh xem lệnh schtasks trước khi tạo.
5. GitHub repo; không bật Pages cho tới khi docs/legal/ có văn bản.

## Cập nhật 23:00 04/12: nhận prompt tổng v2 (docs/PLAN_v2.md)

- Prompt v2 thay PLAN.md, prompt nâng cấp biểu đồ và phần gộp một trang ở chỗ mâu thuẫn. Lúc nhận, holdout chưa mở: tầm quý và so sánh quy tắc thay rổ (mục C) chọn trên 2020–2022 trước khi ghi final_config.json.
- Sửa rò rỉ holdout ở bản dev: publish trước đây hiệu chỉnh (hệ số dốc, khoảng 80%, xác suất), chấm mức A/B/C và IC trên cả kết quả 2023–2026. Nay mọi số đó chỉ dùng kỳ có end_date ≤ min(T, 2022-12-31) khi holdout chưa mở (publish.seen_until). Các số dev đã hiển thị trước giờ này vì vậy có dùng kết quả holdout; việc chọn cấu hình không bị ảnh hưởng (chọn máy móc trên đoạn kiểm định).
- Lần chạy lại toàn bộ (bắt đầu 22:32) dùng mã trực tiếp trong vnq/ (bản chụp mã dự định chưa được ghi vào scripts/full_run.sh). Mỗi bước là một tiến trình riêng nên dùng mã tại lúc bước bắt đầu; vì vậy prep, fm, grid, report của lần này đã gồm tầm quý. Trong lúc chạy không sửa vnq/model và vnq/features.
- Bước 1 (mã đã xong, chờ chạy): tầm quý 63 phiên (đặc trưng tháng, NW 6 trễ); lệnh `model rules` so ba quy tắc (tuần 20/20; tháng 20/20; tháng 20/40) trên đặc trưng xếp hạng thứ Sáu hằng tuần (features --freq wm, định nghĩa như tháng); `--hz` cho prep, fm, grid. Web đăng tháng, quý, năm; tầm tuần không đăng.
- Bước 2 (mã và test xong, chờ mô phỏng): vnq/ledger.py; lệnh `form-baskets`, `rank-weekly`, `score`; ledger/frozen (tạo file độc quyền, không ghi đè; manifest SHA-256; commit git), ledger/final (kết quả đến hạn ghi một lần) và corrections.jsonl (giữ số cũ và mới); Sổ sai lệch phân rã 4 phần; tiêu chí H1–H4; ledger.json và ledger.csv; publish chép sang site/data/ledger.json. tests/test_ledger.py (8 test, dữ liệu giả có đáp án tính tay), tests/test_wording.py (từ cấm VI/EN trên site/ và dữ liệu; đã sửa 2 chỗ "buy/sell" trong phần định nghĩa luồng tiền). scripts/sim_ledger.py: mô phỏng 12 tháng trên đoạn kiểm định, giá cắt ở 2022-12-31.

### Bước 3: 10 quy ước trực quan dùng lại từ website cá nhân (CLAUDE.md, Storm atlas, Housing atlas; bản clone chỉ đọc ở data/cache/site_ref)

1. Mỗi mục là một câu hỏi (h2), một dòng cách đọc (.at-how), một hình, tối đa một hai câu kết luận (p.hs-take). Không bảng hồi quy, sai số chuẩn hay tên kiểm định trong mạch chính; chi tiết để trong details cuối trang.
2. Màu: nền #faf9f5, chữ #23272b, phụ #6b6f72, kẻ #e4e1d8; #1f5f7a chỉ cho link và đối tượng đang chọn. Giá trị có thứ tự dùng dải ấm #efe6cf → #45231c. Nhóm dùng 4 màu cố định #2a6fc0 #d9632e #179a6c #5a4ac4 theo đúng thứ tự, luôn kèm tên nhóm.
3. Chữ: Newsreader cho đoạn đọc và tiêu đề; Be Vietnam Pro cho nhãn, trục, dòng meta. Không thẻ card, bóng, gradient, chữ in hoa toàn bộ, trang trí.
4. Song ngữ: mọi chữ có cặp data-l en/vi; chữ trong JS nằm ở bảng TX của từng file; vẽ lại khi langchange; số EN 1,234.5, VI 1.234,5; dấu +/− luôn hiện.
5. Trạng thái chung trong một đối tượng (VQ.st) và hash (#h=month&s=HPG&sec=Banks) ghi bằng replaceState; sự kiện state, hover-stock; một thanh tìm sticky đi suốt các mục.
6. Tooltip dùng chung .at-tip, ghi bằng textContent; hover trên máy, chạm trên điện thoại; chạm lần hai mở chi tiết.
7. Nhãn đặt tránh chồng (VQ.place), ưu tiên nhãn trên hình thay cho chú giải; chú giải nếu cần thì một dòng dưới hình.
8. Chuyển động: Play/Tạm dừng, từng bước, tốc độ, Từ/Đến; tôn trọng prefers-reduced-motion (không tự chạy, không tween).
9. Hình gắn khi cuộn tới (VQ.lazy); lỗi tải hiện trạng thái hs-failed bằng lời, không im lặng.
10. Bố cục: cột đọc 40rem, mốc 1000px, 375px không cuộn ngang, đoạn đọc căn đều có ngắt từ, nhãn và bảng căn trái; mỗi file JS < 40 KB; D3 7.9.0 từ cdnjs; vùng chạm ≥ 44px trên màn hình cảm ứng.

## Bàn giao 23:05 04/12 (token phiên sắp hết): việc còn lại theo thứ tự

1. Nếu data/logs/full_run.txt chưa có "done (before final)": chờ. Rồi: `python -m vnq features --freq wm`, `python -m vnq model rules` (so 3 quy tắc thay rổ trên 2020–2022; kết quả trong results/experiments.jsonl, stage valid_rules). Báo Thịnh; nếu khác "hằng tháng, vùng giữ 40": dừng, hỏi.
2. Đọc results/validation_report.md, docs/survivorship.md, docs/diagnostics.md (đã gồm tầm quý). Lưu ý: chosen() chọn N/M theo Sharpe, nhưng v2 cố định 20/40 (sổ ghi dùng hằng số N, M trong vnq/ledger.py).
3. `model final`, commit results/final_config.json (kèm dòng attribution), `model holdout --open-holdout` một lần, rồi `publish`, `score`.
4. Mô phỏng sổ ghi: `python scripts/sim_ledger.py --out <thư mục tạm ngoài ledger/>`, xem, rồi xóa thư mục tạm.
5. Reviewer Bước 2 (đã chạy một lần lúc 23:00, xem kết quả ở cuối file này nếu đã ghi) và reviewer Bước 3 (brief trong PLAN_v2).
6. Bước 4: scripts/run_daily.ps1 đã viết (ASCII). Cho Thịnh xem lệnh schtasks trước khi tạo, ví dụ:
   `schtasks /Create /TN vnquant_daily /SC WEEKLY /D MON,TUE,WED,THU,FRI /ST 19:30 /TR "powershell -NoProfile -ExecutionPolicy Bypass -File D:\vnquant\scripts\run_daily.ps1"` (giờ chốt sau khi đo lại thời điểm nguồn có phiên mới, data/logs/timing.jsonl).
7. Bước 5: docs/legal/ đang trống: không bật Pages; báo Thịnh.
8. docs/FINAL_REPORT.md (≤ 2 trang), ảnh docs/screens/.

### Reviewer Bước 2 (23:10): đã sửa và còn treo

Đã sửa:
- (1) Kết quả có suất chưa bán được (kẹt sàn hoặc ngừng giao dịch) có trạng thái "settling", không ghi vào final/. Hết 20 phiên chờ thì chốt theo giá đóng cửa phiên cuối cửa sổ chờ, không dùng giá hôm nay.
- (2) Lũy kế: mã mới không mua được ở phiên đầu được tính là tiền mặt, như basket_score.
- (5) H3: đã vi phạm thì giữ vi phạm (theo chuỗi thua dài nhất).
- (9) Vùng giữ lấy từ rổ đúng lịch gần nhất, không lấy rổ thử ngoài lịch.
- (11) Web ưu tiên rổ official mới nhất.
- (22) sim_ledger không ghi được vào ledger/.

Còn treo, làm trước ngày ra mắt 25/12:
- (3) Phiên hình thành khi thứ Sáu cuối tháng nghỉ lễ; form_baskets đúng lịch phải raise nếu phiên bản không chính thức sau ra mắt; score liệt kê tháng thiếu rổ.
- (4) Dựng danh sách rổ từ manifest và git (hash của commit thêm file; file bị sửa thì chấm theo `git show`; file mất vẫn có dòng "missing").
- (6) Giá mở cửa điều chỉnh sau phiên không khớp: mẫu số là giá đóng cửa có khớp gần nhất (sửa cùng lúc ở ledger.Prices, backtest.py:34, targets.py:27).
- (7) Xác định hủy niêm yết theo danh sách DELISTED, không theo việc thiếu dòng.
- (8) Chặn đóng băng sau giờ mở cửa phiên áp dụng; phiên kế tiếp theo lịch giao dịch, không theo BDay.
- (10) Commit lỗi phải làm lệnh thất bại; commit final/ và corrections.jsonl; hash nối tiếp cho corrections.
- (12)(13) Kết quả rổ so với ngành và phần (iv) thực thi: cùng cửa sổ mở cửa đến mở cửa.
- (14) Nhị thức cho quý và năm: chỉ dùng mẫu không chồng lấn. (15) H2 trên toàn bộ mã đóng băng, sai số phân cụm theo tháng.
- (16)–(26): nhãn rổ thử sau ra mắt; decompose tách hằng số và lưu hệ số dốc đầy đủ; CSV thêm bảng tuần; cột pass để trống khi chưa đến hạn; thêm trường phiên áp dụng vào bản tuần; ghi các ngưỡng cảnh báo H vào changelog; thêm test (Prices.from_panel, _final, score trọn vẹn, form_baskets, realized_lambdas, events_in).

## Trạng thái lúc nhận v3 (14/12/2026)

- Dữ liệu: giá ngày đến phiên 03/12/2026 (prices_daily), BCTC quý (fs_quarterly_pit) từ quý 1/2018 đến known_date 03/12/2026, prop đủ. Lần tải nền 04/12 dừng ở bảng company 850/1.758 mã; insider và ratios chưa tải lại. Mô hình v3 không cần các bảng này (ngành lấy từ icbCode2 của danh sách mã; ratios không dùng vì pit = False). Chưa tải phiên 04/12 đến 14/12.
- Holdout 2023–2026: chưa mở cho mô hình nào. Không có results/holdout_opened.jsonl; mục tiêu trong data/parquet/panel_*.parquet bị che từ end_date 2023-01-01 (end_date lớn nhất có lợi suất: 2022-12-29).
- results/final_config.json: chưa ghi, chưa commit. Thịnh chưa xác nhận so sánh quy tắc thay rổ (mục C của v2).
- Reviewer Bước 2 còn treo: (3), (4), (6), (7), (8), (10), (12)–(26), xem mục Reviewer Bước 2 ở trên. v3 Bước 4 sửa (3), (4), (6), (7), (8), (10).
- Test: 104 test trong tests/, 104 qua (pytest 34 giây). scripts/test_vci.py không thuộc bộ test.
- Nhánh làm việc: v3 (tách từ main 5c9b6e6). Không push.
- Môi trường: .venv có scipy 1.18.1 và lightgbm 4.7.0 (đã ghim). Không có PyMC: Khối A dùng Gibbs viết tay.

## v3: review mô hình (sau Bước 3), 14/12/2026

Reviewer (subagent, không viết code) đối chiếu value.py, blockB.py, bayes.py và results/v3/ với PLAN_v3 Bước 1–3.
- Đạt: không nhìn trước tương lai (as-of, known_date, huấn luyện mở rộng, ω năm Y chỉ dùng dữ liệu đến 31/12/Y−1); công thức ICC, dạng đóng ω = 0, brentq có kiểm đổi dấu; Kalman với quan sát thiếu, Q theo nửa đời; khoảng 80% chỉ hiệu chỉnh trên dữ liệu ≤ 2022; quy tắc ML/baseline áp đúng; số trong validation_v3.md khớp CSV.
- Nghiêm trọng N1: `bayes.run` ở commit fe15b5c lỗi do biến `live` bị ghi đè. Đã sửa (biến `lv`), chạy lại, commit 8d32c04.
- Vừa, đã sửa: V1 báo thêm dốc trong kỳ (khử trung bình theo ngày); V2 cộng Q cho mỗi kỳ không cập nhật (P(κ tháng > 0) 0,874 → 0,858, P(κ năm > 0) 0,939 → 0,905); V4 bộ lọc dùng các kỳ có end_date sau mốc prior, không bỏ kỳ vắt qua mốc. Ghi chú trong validation_v3.md: V3 (κ theo đơn vị mỗi tháng gần như phẳng), V5 (khoảng 80% của v1.0 dùng phần dư bản kiểm định).
- Nhỏ: N2 (nhóm biến động cho mã thiếu vol60) và N3 (phương sai giữa các chuỗi) đã sửa; N10 thêm test (Q theo thời gian, rolling calibration, quy tắc 2/3 năm). N4, N6, N8 ghi trong validation_v3.md. N5: điều kiện ML phủ ≥ 50% số dòng không đổi kết quả (vẫn 1/3 năm); giữ và ghi ở đây. N7: cả hai mô hình có độ phủ 80% chỉ 72–75%, nêu trên web mục 5 và trong REPORT_v3.

## v3: review web (sau Bước 5), 14/12/2026

Reviewer (subagent, không viết code) đọc site/CLAUDE.md, PLAN_v3 Bước 5, ảnh chụp và JSON; chạy Playwright 1440/375, EN/VI. 19/20 số lấy mẫu khớp JSON; không từ cấm, không giá bằng tiền, không chuỗi giá thô, không lỗi console.
- Nghiêm trọng, đã sửa:
  1. index.html thừa một `</div>` làm các mục dính mép màn hình: dựng lại khối đầu trang.
  2. Header stock.html hỏng, không có tên mã ở đầu trang: dựng lại header, thêm h1 "mã · tên", dòng ngành và sàn, tiêu đề tab theo mã.
  3. Câu ROE của VCB ghi ω 0,97 nhưng tỷ lệ thu hẹp tính với 0,94: trang dùng ω sau giới hạn 0,94 và nêu ω ước lượng.
  4. Câu kết luận mục 5 chỉ lấy nhóm đông nhất: thay bằng độ dốc hiệu chỉnh có trọng số; nói thẳng khi dốc ≤ 0 (fm-0.9 tầm tháng −0,37); thêm ghi chú nguồn 2020–2022.
  5. P(vượt) dưới 50% dù ước lượng dương: thêm câu giải thích (ước lượng là trung bình, lợi suất lệch nên kết quả điển hình thấp hơn).
- Vừa, đã sửa: câu "chưa thấy khác biệt rõ" ở mục 1 đổi thành mô tả khoảng 80%; mục 3 thêm trung bình theo nhóm mười phần trăm, ẩn dải khi chưa đủ kỳ, ghi chú điểm bị kẹp, ẩn nhãn ở màn hẹp; mục 2 đổi câu hỏi theo plan, mở ở quý cuối có kết quả và player bắt đầu từ đó, Enter mở trang mã, ghi chú IC 2019–2021 (0,15, t 3,2) từ blockA_ic; mục 4 tô nền 2023–2026, ghi chú bản kiểm định so với v1.0, câu so κ sinh từ dữ liệu; trang mã thêm phần biến chỉ báo thiếu ICC (publish thêm M và hằng số vào `ab`), ghi ngày của ICC, nói rõ 47 kỳ là của bản kiểm định; cuộn ngang 375 px trang mã; tên tháng tiếng Việt trên trục thời gian; khối tiêu chí thất bại không còn lặp và không còn khoảng trống; nhãn "chênh lệch bằng 0"; bỏ số "1." ở rổ; ngày ra mắt lấy từ ledger.json (`launch_planned`); 86% kèm "dưới ngưỡng 90%: chưa rõ"; đếm kỳ đã chấm chỉ tầm tháng của mô hình đang xem; tham chiếu mục cũ; đoạn mở đầu ngắn lại.
- Giữ nguyên, có lý do: màu hai đường ở mục 6 và dải κ/β ở mục 4 là màu nhận diện mô hình và tham số, không phải màu kết quả; trạng thái qua hay chưa qua nêu trong câu. Màu struct-1.0 trùng màu nhóm thanh khoản (hai nhóm không xuất hiện cùng một hình).
- Còn lại (nhỏ): thanh trượt tốc độ của player 16 px, ô chọn ngành 40 px và nút EN/VI nhỏ hơn 44 px trên cảm ứng (có từ trước, dùng chung với website cá nhân); nhãn "new" ở rổ đầu tiên; nhãn đường ở trang mã dùng chú giải thay vì VQ.place.

## v4: mục mở đầu năm mã cao nhất, năm mã thấp nhất, 14/12/2026

- Bước 1: `vnq/publish_v4.py` ghi `site/data/top_bottom.json` (gọi cuối `vnq publish`; chạy riêng `python -m vnq publish --top-only`). tests/test_publish_v4.py đối chiếu 30 số với forecasts_v3.json và screener.json, kiểm không có trường giá.
- Bước 2–3: `site/assets/vnq_top.js` (39 KB), mục `#top` ngay sau dòng trạng thái; CSS cuối style.css. Vẽ theo clientWidth (ResizeObserver); dưới 600 px hình chính cao 320 px, nhãn chỉ ghi mã, thẻ hiện dưới hình khi chạm. Phát lại các kỳ trước theo `past` (rebuilt, 51 ngày cuối tháng).
- QA (Playwright 1440/375, EN/VI, bốn tầm, rê chuột, cả 235 mã, phát lại, reduced-motion): không lỗi console, không cuộn ngang; bật 235 mã: khung hình p95 16,8 ms, tối đa 33 ms (< 50 ms, giữ SVG). Ảnh: docs/screens/v4/.
- Reviewer (subagent, không viết code): không lỗi nghiêm trọng; màu, thứ tự hạng và mọi số khớp JSON. Đã sửa: nút Tháng không thoát chế độ phát lại; nút mô hình đồng bộ với `VQ.st.m`; bỏ ngày phát lại trùng `data_date`; ghi rõ hạng cũ chỉ trong danh sách hôm nay; câu giải thích P(vượt) < 50%; ghi chú riêng khi phát lại; tiêu đề "vượt/kém thị trường nhiều nhất"; "rê chuột hoặc chạm"; Escape không làm mất vị trí bàn phím, Space mở trang mã; chữ của hai màu nhạt đậm hơn; chữ trong ô ma trận theo độ sáng; tên mô hình đầy đủ trong câu kết luận; test từ cấm riêng cho mục #top.
- Còn lại (QUESTIONS_v4): màu khi chưa qua phép thử (Q4), có bỏ `#dots` (Q5), dòng ma trận 24 px khi dùng chuột (Q7).
- Test: 135 qua. Nhánh v4, không push.

## v5 giai đoạn 0: kiểm kê, 15/12/2026

- Nhánh `v5` từ main (737fc53, đã có v4b). `docs/PLAN_v5.md` chép nguyên văn prompt.
- `python -m vnq.v5.inventory` → results/v5/inventory_coverage.csv, inventory_lag.csv, inventory_notes.csv; tài liệu docs/INVENTORY_v5.md.
- Phát hiện: BCTC chỉ có 2018 Q1–2026 Q3. Doanh thu, giá vốn, LN gộp, SG&A 98–100%; vay ngắn hạn 87–91%, vay dài hạn 65–81%, CP lãi vay 87–90%. Thuyết minh chi phí theo yếu tố có trong từ điển chỉ tiêu Vietcap (NOTE `noc140`–`noc145`) nhưng chưa tải; không có doanh thu bộ phận; không có trạng thái ngoại tệ ròng (chỉ đại diện). Chỉ có ICB cấp 2.

## v5 giai đoạn 1: bản đồ thất bại, 15/12/2026

- `python -m vnq.v5.diag --no-log` (lần đầu chạy không có `--no-log` đã ghi 12 lần bỏ nhóm vào experiments.jsonl, stage `diag_v5_ablation`; tổng 76 cấu hình + 12 = 88 < 100). Kết quả: results/v5/diag_*.csv; tài liệu docs/DIAG_v5.md.
- Đối chiếu: IC, t và dốc khớp Bối cảnh đến 4 chữ số. Phát hiện: mu_cal đảo thứ hạng fm-0.9 tầm tháng ở 10/35 kỳ đầu 2020 (dốc gộp âm), nên Q5−Q1 tầm tháng cũ (0,75%, t 0,5) thấp hơn thứ hạng thô mà trang dùng (2,46%, t bootstrap 2,4).
- Nhận định theo quy tắc ghi trước: fm-0.9 có tín hiệu ở tháng và quý; năm chỉ có 2 kỳ độc lập; struct-1.0 chưa thấy khác biệt ở cả ba tầm.
- 2022: nhóm cơ bản hết phần bù (BM, ROE đổi dấu) và nhóm thanh khoản, quy mô, beta đi ngược (IC nhóm −0,077 tháng, −0,192 quý) trong năm thị trường giảm, phân tán cao. Không phải do ngành.
- DSR tầm tháng: 0,90 (22 lần thử) → 0,873 (88 lần thử).
- Reviewer giai đoạn 1: không thấy rò rỉ. Đã sửa: phân rã sai số dùng phần ròng (event_net; phần quanh ngày công bố không tăng rõ năm 2022); câu chuyện 2022 viết lại theo IC đơn biến (giá trị, quy mô, beta, thanh khoản đi ngược; ROE, EP vẫn đúng chiều; quán tính do tiên nghiệm dấu w = 0,25); t của quy tắc = min(|t NW|, |t bootstrap|) nên fm-0.9 tầm quý thành Tín hiệu yếu; sai số chuẩn b_within Driscoll–Kraay; bỏ t của lát cắt ngắn; ghi 6 phép tính khối struct-1.0 (tổng 97 lần thử); JSON không còn NaN; diag_states.csv; docs/QUESTIONS_v5.md Q1–Q7. `python -m vnq.v5.diag --post-only` tính lại từ diag_ev_*.parquet.

## v5 giai đoạn 2: trình bày lại trang, 15/12/2026

- Dữ liệu: `vnq/publish_v5.py` ghi site/data/scoreboard.json, diag.json (`python -m vnq publish --v5-only`); bỏ tầm tuần khỏi top_bottom.json và VQ.HZ4.
- Trang chủ: bảng "Tin được đến đâu?" dưới #top; #top mặc định ước lượng đã hiệu chỉnh (nút Thô), tỷ lệ vượt thực tế theo nhóm hạng thay P(vượt), nút mô hình chuyển xuống #compare; phần (2): sáu thẻ "Mô hình làm gì" (kèm waterfall mã hạng 1 tầm quý), bản đồ thất bại theo năm × nhóm và theo ngành, hiệu chỉnh mười nhóm, mục Bayes của struct-1.0; bỏ #dots và hình phân tán nhỏ ở màn mở đầu; #learn, #trust và bảng kỹ thuật v3 vào Phương pháp.
- Chế độ so sánh (vnq_pin.js, ghim 4 mã hoặc 3 ngành qua hash, mọi trang); sector.html?s= (khung); câu nhận định đầu stock.html.
- Kiểm: shots.py 1440/375, EN/VI, index, stock, sector: không lỗi console, không cuộn ngang. Test: 136 + 4 mới qua. JS lớn nhất vnq_top.js 37 KB.

## v5 giai đoạn 3: dữ liệu cho khối D, 15/12/2026

- docs/DATA_v5.md, docs/IO_MAP_v5.md (dự thảo đăng ký trước, chờ duyệt), QUESTIONS_v5 Q10–Q14, vnq/v5/fetch_note.py (NOTE Vietcap, 711 mã), results/v5/note_coverage_*.csv.
- DỪNG chờ Thịnh: nguồn, bảng ánh xạ, cổng tầng 1, ngưỡng số lần thử.

## v5 giai đoạn 4 và v6: tầng 1 và Stock atlas, 15/12/2026

- Tầng 1 khối D: cổng không đạt (đúng chiều 50,7% < 55%); không làm giai đoạn 5. docs/TIER1_v5.md. DSR với 170 lần thử thật: tháng 0,927, quý 0,862, năm 0,887.
- `vnq atlas-export` → trang cá nhân `data/stocks/`; trang https://buiducthinh4869.github.io/stocks.html (hero 3D, thanh ghim, Phần I–IV, Giới thiệu); site/ của vnquant thành trang chuyển hướng.
- Kiểm: 152 test; qa_atlas 86/86 trên máy, 62/62 trực tiếp; một reviewer code + một reviewer ảnh, đã sửa các lỗi chính (docs/REPORT_v6.md).
