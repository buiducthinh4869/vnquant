# vnquant: prompt tổng v3 (mô hình có cấu trúc + Bayes + website atlas)

Mở session bằng `/model opus`, tại `D:\vnquant`. Thịnh vắng mặt trong suốt phiên: không hỏi, không chờ. Việc nào cần Thịnh quyết thì ghi vào `docs/QUESTIONS_v3.md`, chọn phương án an toàn ghi trong prompt này, rồi làm tiếp phần khác.

Bước đầu tiên: chép nguyên văn prompt này vào `docs/PLAN_v3.md`. Chỗ nào mâu thuẫn với PLAN.md hoặc PLAN_v2.md thì theo v3. Nguyên tắc công bố A–I của v2 vẫn giữ nguyên và đứng trên mọi yêu cầu khác.

# Bối cảnh

vnquant là **dự án nghiên cứu** của Thịnh, một nhà kinh tế. Mục tiêu là xây một mô hình dự báo lợi suất vượt thị trường của cổ phiếu Việt Nam ở các tầm tuần, tháng, quý, năm. Mọi dự báo được đóng băng trước, rồi công khai toàn bộ kết quả thực tế và mức sai lệch. Mô hình tự cập nhật bằng Bayes từ các sai lệch đó theo quy tắc ghi trước. Dự án không môi giới, không khuyến nghị và không nêu giá mua.

Các quyết định đã chốt trong buổi bàn ngày 14/12/2026:
1. **Mô hình mới v1.0 gồm ba khối:** A (giá trị nội tại, đầu ra là chi phí vốn ngầm định ICC), B (tín hiệu ngắn hạn và ma sát thị trường), C (lớp Bayes ghép và cập nhật).
2. **Mô hình Fama–MacBeth hiện tại (0.9) giữ nguyên làm mô hình đối chứng.** Sổ ghi đóng băng cả hai. Mô hình mới phải thắng mô hình cũ trên kết quả trực tiếp.
3. **Website trực quan, có biểu đồ đẹp khiến người đọc nán lại, và minh bạch về phương pháp lẫn sai lệch.** Giữ hệ thiết kế của website cá nhân, theo site/CLAUDE.md và 10 quy ước ở PROGRESS.md mục Bước 3.
4. **Không công bố giá mua, giá mục tiêu hay giá trị hợp lý bằng tiền.** Chỉ công bố ICC (%), lợi suất vượt thị trường kỳ vọng (%), xác suất, khoảng và thứ hạng. Không công bố chuỗi giá thô (docs/legal.md).

# Đọc trước khi làm (bắt buộc)

docs/PROGRESS.md, docs/PLAN_v2.md, docs/legal.md, docs/vci_feasibility.md, docs/feature_coverage.md, results/validation_report.md, docs/diagnostics.md, site/CLAUDE.md, vnq/features.py, vnq/ledger.py, vnq/publish.py, vnq/model/*.py.

Sau đó ghi vào PROGRESS.md một mục "Trạng thái lúc nhận v3" gồm:
- dữ liệu đã tải đủ chưa;
- holdout 2023–2026 đã mở chưa, và cho mô hình nào;
- `final_config.json` đã commit chưa;
- các việc còn treo của Reviewer Bước 2;
- số test hiện có và số test đang qua.

# Dữ liệu và ràng buộc

- **Input:** `data/parquet/*`, DuckDB của `vnq/db.py`, `ledger/`, `results/`. Không sửa dữ liệu thô (`data/raw`), không ghi đè file trong `ledger/frozen`.
- **BCTC chỉ có từ quý 1/2018 và là số đã sửa lại.** Mọi khối dùng BCTC chỉ ước lượng trên known_date ≤ 2022-12-31. Không dùng `ratios` (pit = False).
- **Trước 2022 có thiên lệch sống sót** (docs/survivorship.md). Ghi rõ trong mọi bảng kiểm định.
- **Công cụ:** Python với các package đã ghim trong requirements.txt. Được thêm `scipy` và `lightgbm` nếu chưa có, ghim phiên bản. Không thêm framework web. D3 7.9.0 từ cdnjs.
- **Máy từng thiếu RAM:** tối đa 4 tiến trình song song. Chạy nền thì ghi log vào `data/logs/`.
- **Git:** làm trên nhánh `v3`, commit theo từng bước có thông điệp rõ ràng. **Không push**, không bật hoặc đổi GitHub Pages, không tạo Task Scheduler, không xóa file của Thịnh. File không còn dùng thì chuyển vào `_attic_v3/` (gitignore).

# Các bước

## Bước 0. Dọn nền
- Chạy toàn bộ test. Test đang hỏng thì sửa trước, hoặc ghi lý do nếu không phải lỗi của code.
- Xong khi: mọi test qua và mục "Trạng thái lúc nhận v3" đã ghi.

## Bước 1. Khối A: giá trị nội tại và ICC → `vnq/model/value.py`, `results/v3/blockA_*.csv`

**Bảng quý theo mã** (as-of theo known_date, dùng lại `features.fs_asof`):
- B là vốn chủ sở hữu thuộc công ty mẹ (bsa78).
- NI là lợi nhuận sau thuế thuộc công ty mẹ, cộng 4 quý (isa22).
- ROE = NI / trung bình B đầu kỳ và cuối kỳ.
- Bỏ các mã có B ≤ 0, hoặc có dưới 4 quý dữ liệu. Winsorize ROE ở mức 1% và 99% theo từng ngày.

**Động học ROE thặng dư** (Ohlson 1995):
- Phương trình: x_{i,t+4q} = ω_s · x_{i,t} + ε, với x = ROE − ROE̅_t (lệch khỏi trung vị chéo của ngày t).
- Ước lượng Bayes phân cấp theo ngành ICB cấp 2: ω_s ~ N(ω, τ²), prior ω ~ N(0,7; 0,15²), τ ~ Half-Normal(0,2). Dùng PyMC nếu cài được, nếu không thì Gibbs hoặc empirical Bayes viết tay (ghi rõ đã dùng cách nào).
- Mẫu: known_date ≤ 2022-12-31.
- Xuất hậu nghiệm ω_s (trung bình và khoảng 90%) ra `results/v3/omega.csv`.

**Dự báo ROE 1 và 2 năm tới:**
- Baseline là động học ω ở trên.
- Ứng viên ML là LightGBM, đặc trưng gồm lịch sử ROE 8 quý, tăng trưởng doanh thu và lợi nhuận, dồn tích, tài sản, ngành, quy mô, đà giá 12 tháng.
- Huấn luyện mở rộng theo năm, chỉ dùng dữ liệu đã biết.
- **Quy tắc chọn ghi trước:** ML được dùng nếu sai số tuyệt đối trung vị ngoài mẫu thấp hơn baseline ở ít nhất 2 trong 3 năm 2020, 2021, 2022. Nếu không, dùng baseline. Ghi kết quả vào `results/v3/roe_forecast_eval.csv`.

**ICC:**
- Giải P = B·[1 + Σ_{k=1..2} (ROÊ_k − r)/(1+r)^k + TV], trong đó TV là phần ROE thặng dư năm 2 phai theo ω_s đến vô hạn, chiết khấu về hiện tại.
- Giải r bằng brentq trên [−0,05; 0,60]. Không có nghiệm thì để NaN và gắn cờ `icc_flag`.
- P là vốn hóa thị trường tại ngày t: giá gốc × số cổ phiếu as-of.
- Không cần lãi suất phi rủi ro vì đầu ra chính là ICC tương đối (trừ trung vị chéo). Ghi vào `docs/QUESTIONS_v3.md` rằng lợi suất trái phiếu chính phủ cần thêm sau, cho phần ICC tuyệt đối.

**Kiểm định ghi trước trên 2019–2022:**
- rank IC của ICC tương đối với lợi suất vượt thị trường tầm tháng, quý, năm, t Newey–West.
- Phần trăm mã có ICC (độ phủ).
- So với tín hiệu BM và EP hiện có.

Xong khi:
- có `omega.csv`, `roe_forecast_eval.csv`, `icc_panel.parquet`, `blockA_ic.csv`;
- có test với dữ liệu giả có đáp án tính tay: ICC của một mã có ROE = r phải bằng r; khi ω = 0 công thức phải trở về dạng đóng.

## Bước 2. Khối B: tín hiệu ngắn hạn → `vnq/model/blockB.py`

- Khối B là Fama–MacBeth hiện có, **chỉ trên ba nhóm tín hiệu không dùng BCTC**: đà và đảo chiều, thanh khoản–quy mô–rủi ro, dòng tiền (khối ngoại, room, tự doanh).
- Giữ nguyên cổng dấu và cách chọn cấu hình như cũ. Ước lượng trên 2010–2019, kiểm định trên 2020–2022.
- Không dựng hệ cầu Koijen–Yogo ở phiên này. Ghi ý tưởng đó vào `docs/QUESTIONS_v3.md` làm hướng nghiên cứu riêng.
- Xong khi: có `results/v3/blockB_ic.csv` theo tầm.

## Bước 3. Khối C: ghép và Bayes → `vnq/model/bayes.py`

**Ghép theo tầm h ∈ {tuần, tháng, quý, năm}:**
- r_{i,h} − r_{m,h} = a_h + κ_h·z(ICC_i) + β_h·z(B_{i,h}) + e.
- z là chuẩn hóa hạng chéo về [−0,5; 0,5].
- Tầm tuần chỉ dùng z(B). Khi ICC thiếu, đặt z(ICC) = 0 và thêm chỉ báo thiếu.

**Prior:**
- Lấy từ hồi quy Fama–MacBeth của chính phương trình trên, 2019–2022 cho κ và 2010–2022 cho β.
- Phương sai prior bằng phương sai FM chia cho δ = 0,25 (power prior ghi trước).

**Cập nhật:**
- Bộ lọc Kalman, trạng thái θ_t = (a, κ, β), bước ngẫu nhiên θ_t = θ_{t−1} + η.
- Q được chọn để nửa đời thông tin khoảng 3 năm (ghi công thức và giá trị).
- Quan sát mỗi kỳ là hệ số chéo của kỳ đến hạn và phương sai lấy mẫu của nó.
- Tầm chồng lấn (quý, năm): chỉ cập nhật bằng các kỳ không chồng lấn, nhưng chạy song song các chuỗi lệch pha và lấy trung bình hậu nghiệm. Ghi rõ cách làm trong Phương pháp.

**Dự báo mỗi mã:**
- Trung bình hậu nghiệm.
- Khoảng 80% từ phân phối dự báo hậu nghiệm, gồm bất định hệ số cộng phương sai riêng của mã. Phương sai riêng lấy theo nhóm biến động 60 phiên, hiệu chỉnh phân vị trên dữ liệu ≤ 2022.
- Xác suất vượt thị trường.

**Độ tin cậy ba lớp:**
- (1) theo dự báo: xác suất và khoảng;
- (2) theo tầm: P(κ_h > 0) và P(β_h > 0) hậu nghiệm, cùng P(hệ số dốc hiệu chỉnh > 0);
- (3) kiểm tra hiệu chỉnh: tỷ lệ ngoài khoảng 80% và Brier score theo thời gian.

**Kiểm định ghi trước:**
- κ_h tăng theo tầm (tháng < quý < năm). Kiểm bằng xác suất hậu nghiệm của từng cặp.
- Báo cáo kết quả dù đạt hay không.

**Phân biệt hai loại thay đổi:**
- Cập nhật Kalman là tự động.
- Ước lượng lại ω, mô hình ROE và khối B là việc thủ công, tối đa mỗi năm một lần. Mỗi lần là một phiên bản mới trong changelog, không áp ngược.
- Ghi điều này vào Nguyên tắc công bố (mục I, thay đổi).

Xong khi: có `results/v3/validation_v3.md`. Báo cáo này so v1.0 với 0.9 trên 2020–2022 theo IC, Q5−Q1 sau phí, dốc hiệu chỉnh và độ phủ khoảng 80%, mỗi tầm một dòng, và ghi thẳng tầm nào v1.0 thua.

## Bước 4. Holdout và sổ ghi

- **Không mở holdout ở phiên này.** Chuẩn bị `final_config_v3.json` và lệnh mở. Ghi vào `docs/QUESTIONS_v3.md`:
  - lệnh cần chạy;
  - holdout 2023–2026 đã từng mở cho 0.9 chưa;
  - nếu đã mở, kết quả v1.0 trên đoạn đó sẽ được gắn nhãn đã xem trước, và chỉ sổ ghi trực tiếp là phép thử sạch.
- **Sổ ghi:**
  - `form-baskets` đóng băng cả hai mô hình (`model_id`: `fm-0.9`, `struct-1.0`), cùng quy tắc 20/40.
  - Rổ của v1.0 trước khi Thịnh chốt có trạng thái trial.
  - Tệp đóng băng thêm tham số hậu nghiệm θ và hash của `omega.csv`.
  - `score` chấm cả hai.
  - Thêm bảng so hai mô hình vào ledger.json.
- **Sửa các mục treo (3), (4), (6), (7), (8), (10) của Reviewer Bước 2** (PROGRESS.md). Mỗi mục có test.
- **Tầm tuần:** đăng thứ hạng và kết quả. Câu mô tả ghi rõ chênh lệch ròng sau chi phí so với ngưỡng khoảng 0,4% một vòng mua bán.

## Bước 5. Website v3 → `site/`

**Bố cục.** Giữ một trang atlas `index.html`, thêm trang mã riêng `stock.html?s=XXX`, vì người đọc đến xem một mã không phải cuộn 13.000 px. Thứ tự trang chính, mỗi mục là một câu hỏi:

0. **Màn hình đầu.** Không có đoạn văn dài. Gồm:
   - một câu tiêu đề ngắn;
   - ba con số lớn: số kỳ đã chấm; chênh lệch rổ đỉnh trừ rổ đáy đến nay (hoặc chưa có kỳ đến hạn); P(κ_tháng > 0);
   - biểu đồ chủ đạo nhỏ của mục 3.
1. **Mô hình đang xếp mã nào cao nhất và thấp nhất, theo tầm?**
   - Biểu đồ chấm, mỗi mã một dòng gồm điểm trung bình, khoảng 80% và xác suất.
   - Nút chọn tuần, tháng, quý, năm.
   - Màu theo độ tin cậy lớp 2; tầm chưa qua cổng để xám.
   - Có nút chuyển giữa hai mô hình.
2. **Giá đang hàm ý lợi suất bao nhiêu?**
   - Bản đồ phân tán: trục ngang ICC, trục dọc lợi suất vượt thị trường 12 tháng sau (chỉ cho các kỳ đã đến hạn), chấm theo ngành.
   - Có Play qua các tháng.
   - Trong năm gần nhất chưa có kết quả, chấm nằm trên trục ngang và để rỗng.
3. **Mô hình đã sai thế nào?** Đây là hình chủ đạo.
   - Mỗi dự báo đã đóng băng là một chấm: trục ngang là dự báo, trục dọc là thực tế.
   - Đường hồi quy hậu nghiệm và dải 90% cập nhật khi Play qua từng kỳ.
   - Bên cạnh là phân rã sai lệch 4 phần.
4. **Sau mỗi kỳ, mô hình học được gì?**
   - Dải hậu nghiệm của κ_h và β_h theo thời gian, bốn tầm xếp nhỏ cạnh nhau.
   - Dải ω_s theo ngành.
   - Câu kết luận nêu thẳng khi chưa thấy khác biệt.
5. **Độ tin cậy có đúng không?**
   - Biểu đồ hiệu chỉnh trực tiếp (xác suất dự báo theo nhóm so với tần suất thực tế).
   - Tỷ lệ ngoài khoảng 80% theo thời gian so với đường 20%.
6. **Hai mô hình so với nhau:** lũy kế chênh lệch đỉnh trừ đáy của `struct-1.0` so với `fm-0.9` và thị trường.
7. **Kiểm định lịch sử** (giữ, sửa lỗi hiển thị). **Phương pháp**, **Nguyên tắc công bố** và **Changelog** để trong details.

**Trang mã:**
- Thẻ tóm tắt (thứ hạng theo tầm, xác suất, khoảng).
- ICC của mã theo thời gian so với trung vị ngành.
- ROE thực tế so với đường phai dự báo theo ω.
- Đóng góp của khối A và khối B.
- Các dự báo trước đây so với thực tế.
- Lịch sử vào rổ, định giá và sự kiện (giữ phần đã có).

**Biểu đồ đẹp và giữ người đọc lâu hơn, theo các quy ước sau:**
- Chuyển cảnh mượt khi đổi tầm hoặc mô hình (D3 transition 400–600 ms; tắt khi prefers-reduced-motion).
- Nhãn đặt trực tiếp trên hình thay cho chú giải.
- Hover một mã thì mã đó sáng lên ở mọi hình (sự kiện `hover-stock`).
- Mỗi hình có một câu kết luận sinh từ dữ liệu.
- Không trang trí, không bóng, không gradient.
- Tham khảo cách làm của Storm atlas và Housing atlas trên website cá nhân (`data/cache/site_ref`).

**Lỗi phải sửa** (tìm thấy khi chụp bản hiện tại ngày 14/12/2026):
- Trục beeswarm có nhãn trùng (−1%, −1%, +1%, +1%, +2%, +2%) do làm tròn: định dạng theo bước vạch.
- Mục kết quả lặp khối Tiêu chí thất bại hai lần và có khoảng trống lớn.
- Mục 7 trống khi chụp không giao diện: kiểm tra `VQ.lazy` và lỗi tải.
- Thanh dính đè lên biểu đồ định giá của mục 6.
- Streamgraph dòng tiền bị một gai năm 2025 kéo trục tới −60.000: đổi sang lưới nhỏ theo ngành hoặc thanh phân kỳ, thang đo cắt ở phân vị 99%.
- 16 hình nhỏ tín hiệu gần như toàn xám: thay bằng một biểu đồ gọn (thanh lũy kế cuối kỳ theo nhóm), cho phép mở rộng xem từng hình.
- Đoạn cách đọc mỗi mục rút về tối đa 2 câu, phần còn lại cho vào details.
- Bỏ nhãn new lặp trên mọi dòng (chỉ giữ khi mã mới vào rổ so với kỳ trước).

**Câu chữ và pháp lý:**
- Mở rộng `tests/test_wording.py`, cấm thêm: đáng mua, giá mua, giá mục tiêu, giá hợp lý, nên nắm giữ, target price, fair value, entry price, worth buying.
- Giữ chân trang pháp lý. Mọi chữ đều song ngữ.

**Hợp đồng dữ liệu:** cập nhật `site/CLAUDE.md` cho mọi file JSON mới, gồm `model_compare.json`, `posterior.json`, `icc.json`, và các trường mới trong `stock/{SYM}.json`. JSON chỉ do `vnq publish` ghi.

Xong khi:
- `scripts/shots.py` chụp được index và 3 trang mã (một ngân hàng, một mã VN30, một mã UPCoM) ở 1440 và 375 px, EN và VI;
- không có lỗi console;
- scrollWidth ≤ chiều rộng khung nhìn;
- mỗi file JS < 40 KB;
- test câu chữ qua.

# Dừng lại thay vì tự sửa spec (ghi vào docs/QUESTIONS_v3.md, làm tiếp phần khác)

- Độ phủ ICC < 60% số mã trong universe tháng 2020–2022.
- ω hậu nghiệm ngoài khoảng [0; 1] ở quá 3 ngành, hoặc trung bình ω < 0,3.
- IC của ICC tầm năm âm với t < −2, tức trái dấu lý thuyết.
- Kết quả v1.0 kém 0.9 ở mọi tầm: vẫn làm web, nhưng mặc định hiển thị 0.9 và ghi rõ lý do.
- Bất kỳ việc nào cần mở holdout, push, bật Pages, đổi câu chữ pháp lý ở chân trang, hoặc xóa file.
- Số liệu trên web không khớp JSON, hoặc JSON không khớp `results/`.

# Kiểm tra cuối (bắt buộc)

Sau Bước 3 và sau Bước 5, gọi subagent `reviewer` (định nghĩa ở cuối; tạo nếu chưa có). Mỗi lần một brief riêng, chỉ đưa đúng các file cần đối chiếu.

**Reviewer mô hình**, sau Bước 3, brief:
> Bạn không viết code này. Đối chiếu vnq/model/value.py, blockB.py, bayes.py và các file results/v3/ với docs/PLAN_v3.md mục Bước 1–3. Kiểm tra: (1) không nhìn trước tương lai (known_date, as-of, huấn luyện mở rộng); (2) công thức ICC và nghiệm brentq; (3) prior, Q và phương trình Kalman, bao gồm xử lý tầm chồng lấn; (4) khoảng 80% có được hiệu chỉnh chỉ trên dữ liệu ≤ 2022; (5) quy tắc chọn ML hay baseline được áp đúng như ghi trước; (6) số trong validation_v3.md khớp file CSV. Liệt kê vấn đề theo mức nghiêm trọng, kèm file:line và cách sửa.

**Reviewer web**, sau Bước 5, brief:
> Bạn không viết code này. Đọc site/CLAUDE.md, docs/PLAN_v3.md Bước 5, các ảnh chụp trong site/_shots/ và site/data/*.json. Kiểm tra: (1) mọi số trên trang khớp JSON (lấy mẫu 20 số); (2) không có từ cấm, không có giá bằng tiền, không có chuỗi giá thô; (3) màu theo cổng (chưa qua thì xám); (4) mỗi mục đủ câu hỏi, cách đọc, hình, kết luận; (5) 375 px không cuộn ngang, vùng chạm ≥ 44 px, có bàn phím và reduced-motion; (6) hình nào khó đọc hoặc gây hiểu nhầm. Liệt kê vấn đề theo mức nghiêm trọng, kèm file:line và cách sửa.

Sửa mọi vấn đề nghiêm trọng rồi mới báo xong. Ghi kết quả hai lần review và cách sửa vào PROGRESS.md.

# Báo cáo khi xong

Ghi vào `docs/REPORT_v3.md`, tối đa 2 trang, kèm ảnh ở `docs/screens/v3/`:
- đã làm gì;
- bảng so v1.0 với 0.9;
- ω theo ngành, κ_h và P(κ_h > 0);
- các điểm dừng đã gặp;
- kết quả review;
- danh sách việc Thịnh cần quyết (trỏ tới QUESTIONS_v3.md);
- lệnh để xem web cục bộ: `cd D:\vnquant\site; python -m http.server 8765`.

Câu chữ báo cáo theo quy tắc: khớp mức khẳng định với bằng chứng, không tính từ mạnh, không dấu ngoặc kép.

# Phụ lục: subagent reviewer

Lưu thành `~/.claude/agents/reviewer.md` nếu chưa có:

```
---
name: reviewer
description: Independent check of econometric and code logic after implementation - sample construction, identification assumptions, look-ahead bias, sign and magnitude sanity, numbers in reports matching output files.
tools: Read, Grep, Glob, Bash
model: opus
---
You did not write this code. Check it against the stated design. List problems ranked by severity with file:line and a concrete fix. Do not edit files.
```
