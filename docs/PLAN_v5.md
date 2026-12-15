# vnquant: prompt v5. Trình bày lại, chẩn đoán mô hình, khối đầu vào–đầu ra (khối D)

Mở session bằng `/model opus`, tại `D:\vnquant`. Bước đầu tiên:
1. `git pull` trên main (main đã có v4b: biểu đồ năm mã cao, thấp mở đầu trang).
2. Tạo nhánh `v5`.
3. Chép nguyên văn prompt này vào `docs/PLAN_v5.md`.

Nguyên tắc công bố A–I, PLAN_v3, PLAN_v4, `site/CLAUDE.md` và `docs/legal.md` vẫn giữ hiệu lực.

# Bối cảnh
- vnquant xếp hạng khoảng 235 mã đủ thanh khoản theo lợi suất vượt thị trường kỳ vọng. Có hai mô hình:
  - fm-0.9: Fama–MacBeth, λ = w·EWMA_h + (1−w)·prior theo dấu; mặc định trên trang.
  - struct-1.0: khối A (ICC, ω Bayes phân cấp), khối B (Fama–MacBeth trên tín hiệu không dùng BCTC), khối C (Kalman, power prior δ = 0,25, nửa đời 3 năm).
- Kết quả kiểm định 2020–2022 của fm-0.9:
  - IC: tháng 0,059, quý 0,055, năm 0,064.
  - Q5−Q1 sau phí: tháng +0,75%/tháng (t 0,5); quý +4,8% (t ≈ 2); năm +12,6% nhưng chỉ khoảng 2 năm độc lập.
  - IC tháng theo năm: 2020 0,088; 2021 0,077; 2022 0,006.
  - Hệ số dốc hiệu chỉnh gộp 0,08, trong ngày 0,41. Brier ≈ 0,25. Khoảng 80% chỉ phủ 72–75%.
  - LightGBM IC 0,011. Đã thử 76 cấu hình. Holdout 2023–11/2026 chưa mở; `final_config.json` chưa commit.
- Thịnh là nhà kinh tế. Ưu tiên theo thứ tự:
  1. diễn giải được mô hình đúng ở đâu, sai ở đâu, vì sao;
  2. rồi mới đến độ chính xác.
- Người xem gồm cả người không chuyên. Mỗi kết quả phải kèm câu diễn giải bằng lời thường.
- Quyết định đã chốt:
  1. Bỏ tầm tuần khỏi trang và khỏi đánh giá chính. Giữ số cũ trong phần Phương pháp.
  2. Thêm khối D (đầu vào–đầu ra) tích hợp vào khối C, gồm tầng 1 (dự báo kết quả kinh doanh) và tầng 2 (phương trình lợi suất), như mục Spec.
  3. Trang chính có ba phần:
     - (1) mô hình dự báo mã nào, tin được đến đâu;
     - (2) mô hình làm gì từng bước, bước nào tốt, bước nào chưa, vì sao;
     - (3) theo ngành và theo mã.
     Trang chính giữ (1) và tóm tắt (2) có mở rộng tại chỗ. Trang ngành `sector.html?s=` và trang mã `stock.html?s=` dùng chung trạng thái qua hash. Có chế độ so sánh: ghim tối đa 4 mã hoặc 3 ngành, xem cạnh nhau, mở được ở mọi trang.
  4. Thông tin nhiều nhưng phân tầng: câu kết luận, rồi hình, rồi chi tiết khi bấm.

# Dữ liệu và ràng buộc
- Input: `D:\vnquant\data\` (parquet hiện có), `results/`, `site/data/`. Không sửa dữ liệu gốc.
- Output:
  - kết quả: `results/v5/`;
  - dữ liệu mới: `data/raw/v5/`, kèm `data/raw/v5/SOURCES.md` ghi nguồn, ngày tải, điều khoản sử dụng;
  - tài liệu: `docs/`;
  - trang: `site/`.
- `site/data/` chỉ được ghi bởi `python -m vnq publish`.
- Công cụ: Python (pandas, numpy, scipy, statsmodels, arch nếu cần GARCH), D3 7.9.0 cho trang. Không thêm framework.
- Pháp lý:
  - không công bố giá, chuỗi giá, khối lượng;
  - không dùng khuyến nghị hay giá mục tiêu của Vietcap ở bất kỳ đâu;
  - nguồn ngoài chỉ dùng khi điều khoản cho phép; không chắc thì ghi `docs/QUESTIONS_v5.md` và dừng nguồn đó.
- Holdout: không mở trong prompt này. Mọi phép thử mới chỉ dùng kỳ có end_date ≤ 2022-12-31 (`vnq/model/lock.py`).
- Mỗi cấu hình hay biến thể thử trên đoạn kiểm định đều ghi vào `results/experiments.jsonl`. DSR tính lại với tổng số đã thử.
- Mỗi file JS dưới 40 KB, song ngữ EN/VI theo `site/CLAUDE.md`, chạy được ở 375 px không cuộn ngang.

# Các giai đoạn

Session này làm giai đoạn 0 → 3 rồi DỪNG. Giai đoạn 4 → 6 chỉ làm khi Thịnh viết "làm tiếp giai đoạn N". Mỗi giai đoạn xong thì:
- commit trên nhánh v5;
- ghi một mục vào `docs/PROGRESS.md`;
- cập nhật `docs/REPORT_v5.md`.

Không push khi chưa có lệnh của Thịnh.

## Giai đoạn 0. Đọc và kiểm kê
Đọc `docs/PLAN_v3.md`, `PLAN_v4.md`, `QUESTIONS_v4.md`, `site/CLAUDE.md`, `vnq/features.py`, `vnq/model/*.py`, `results/validation_report.md`.

Ghi `docs/INVENTORY_v5.md` gồm:
- các bảng parquet và cột BCTC hiện có;
- đặc biệt: có hay không thuyết minh "chi phí sản xuất kinh doanh theo yếu tố", doanh thu theo bộ phận, nợ vay, khoản mục ngoại tệ, kỳ báo cáo năm hay quý, độ phủ theo năm.

Xong khi: bảng độ phủ theo năm cho từng khoản mục.

## Giai đoạn 1. Chẩn đoán mô hình hiện tại (bản đồ thất bại)
Trên đoạn 2020–2022 (và 2015–2019 giả ngoài mẫu nếu có), cho fm-0.9 và struct-1.0, tầm tháng, quý, năm:
1. IC và Q5−Q1 sau phí, cắt theo: năm; nhóm tín hiệu (đà và đảo chiều, thanh khoản–quy mô–rủi ro, dòng tiền, cơ bản); ngành ICB cấp 2; ngũ phân vị vốn hóa; trạng thái thị trường (sigma_z cao/thấp, trend ±1); trước và sau khi trừ trung bình ngành của y.
2. Từng tín hiệu: λ̂ trung bình, t Newey–West, đúng dấu kỳ vọng không, λ̂ theo năm. Tìm tín hiệu đổi dấu năm 2022.
3. Loại bỏ từng nhóm (ablation): IC khi bỏ từng nhóm tín hiệu.
4. Tách sai số dự báo thành: thị trường chung, ngành, sự kiện doanh nghiệp (cửa sổ ±3 phiên quanh ngày công bố BCTC nếu có known_date), phần còn lại.
5. Tương quan hạng giữa dự báo fm-0.9 và struct-1.0 theo kỳ.
6. Số kỳ độc lập (không chồng lấn) mỗi tầm. Q5−Q1 tính trên kỳ không chồng lấn và bằng bootstrap khối (khối = H phiên).
7. Hiệu chỉnh trong ngày: hệ số b_within từ hồi quy y lên μ̂ có hiệu ứng cố định theo ngày. So với b gộp.
8. Bảng hiệu chỉnh 10 nhóm: trung bình μ̂ và trung bình y theo thập phân vị μ̂, kèm khoảng tin cậy.

Output:
- `results/v5/diag_*.csv`;
- `docs/DIAG_v5.md`: mỗi phát hiện một câu kết luận bằng lời thường, kèm số;
- dữ liệu cho trang ở giai đoạn 2.

Xong khi: DIAG_v5.md trả lời được "vì sao 2022 mất tín hiệu" bằng bằng chứng, hoặc nói rõ chưa trả lời được.

## Giai đoạn 2. Trình bày lại trang (với mô hình hiện có)
Bỏ tầm tuần ở trang chính, `top_bottom.json` và các mục. Sửa test liên quan.

Phần (1), ngay dưới biểu đồ mở đầu `#top`, thêm bảng "Tin được đến đâu?":
- Mỗi tầm một dòng: IC; số kỳ nhóm cao thắng nhóm thấp sau phí trên tổng số kỳ; Q5−Q1 sau phí kèm khoảng 90% từ bootstrap khối; số kỳ độc lập; hệ số phóng đại 1/b_within; nhận định bằng chữ.
- Quy tắc nhận định, ghi trước:
  - "Chưa thấy khác biệt" khi |t| < 1 hoặc số kỳ độc lập < 5;
  - "Tín hiệu yếu" khi 1 ≤ t < 2;
  - "Có tín hiệu" khi t ≥ 2 và số kỳ độc lập ≥ 10.
- Hình mở đầu và bảng bên phải mặc định hiện ước lượng đã hiệu chỉnh μ̂·b_within. Có nút xem bản thô.
- P(vượt) trong bảng bên phải thay bằng tỷ lệ vượt thị trường thực tế của nhóm hạng tương ứng (nhóm 5 đầu, 5 cuối, thập phân vị) trên đoạn kiểm định.

Phần (2), "Mô hình làm gì": chuỗi thẻ, mỗi bước một thẻ (dữ liệu và universe → tín hiệu → trọng số λ → ước lượng → hiệu chỉnh → kết quả). Mỗi thẻ có:
- (a) một câu bước này làm gì;
- (b) một hình;
- (c) nhận định tốt hay chưa, kèm số từ giai đoạn 1;
- (d) phần mở rộng có phương trình (KaTeX qua cdnjs, hoặc chữ thường nếu nặng quá 40 KB).

Thêm vào phần (2):
- Ví dụ xuyên suốt: chọn mã hạng 1 tầm quý, biểu đồ thác nước đóng góp từng tín hiệu từ λ·z đến μ̂ đến μ̂ đã hiệu chỉnh.
- "Bản đồ thất bại": ma trận IC theo năm × nhóm tín hiệu và theo ngành, kèm câu diễn giải.
- Thay hình phân tán estimate–outcome bằng hình hiệu chỉnh 10 nhóm (trục dọc ±5%).
- Mục học Bayes đổi tên "Mô hình cập nhật niềm tin theo Bayes ra sao?":
  - thêm hình prior → posterior của κ, β cho mỗi tầm;
  - đoạn 2023–2026 thay bằng dòng "chưa cập nhật vì holdout còn đóng";
  - ghi rõ đây là struct-1.0 và kết quả của nó.
- Bỏ mục `#dots` (trùng `#top`). Chuyển `#learn` chi tiết, `#trust` và bảng kỹ thuật vào phần Phương pháp, dạng mở rộng. Nút struct-1.0 ở hình mở đầu chuyển về mục so sánh mô hình.

Trang mã `stock.html`: thêm câu nhận định đầu trang sinh từ dữ liệu, ví dụ "Mô hình xếp AAN ở giữa bảng; chưa có tín hiệu rõ ở tầm nào". Gỡ dòng "Test version" nếu trạng thái cho phép; nếu không thì giữ và ghi QUESTIONS.

Chế độ so sánh và trạng thái chung qua hash: làm ở giai đoạn 2. Trang ngành dựng khung ở giai đoạn 2, điền khối D ở giai đoạn 6.

Mọi số trên trang sinh từ JSON do `vnq publish` ghi (thêm `scoreboard.json`, `diag.json`). Không viết số tay trong HTML.

Xong khi:
- ảnh `scripts/shots.py` ở 1440 và 375 px, EN và VI;
- không lỗi console, không cuộn ngang;
- test qua.

## Giai đoạn 3. Khảo sát dữ liệu cho khối D. DỪNG ở cuối giai đoạn này
Ghi `docs/DATA_v5.md`. Mỗi nguồn ghi: tồn tại không, tần suất, có ngày công bố để dựng đúng thời điểm không, độ phủ 2010–2026, điều khoản sử dụng, cách tải. Các nguồn:
1. Từ BCTC đã có: tỷ trọng chi phí theo yếu tố σ_{i,m}; COGS/doanh thu; SG&A; nợ vay L_i; trạng thái ngoại tệ ròng X_i; doanh thu theo bộ phận. Ngày công bố BCTC từng quý (known_date) cho nghiên cứu sự kiện.
2. Giá hàng hóa: World Bank Pink Sheet (tháng). Giá trong nước nếu có: thép, xi măng, lợn hơi, urê.
3. Vĩ mô: Tổng cục Thống kê (chỉ số sản xuất theo ngành, bán lẻ, xuất khẩu theo mặt hàng, kèm ngày công bố hằng tháng), NHNN (lãi suất, tăng trưởng tín dụng), tỷ giá USD/VND.
4. Kế hoạch lợi nhuận tại đại hội cổ đông (công bố thông tin HOSE, HNX): khả thi không, có ngày không, có cấu trúc không.

Đề xuất bảng ánh xạ ngành → 2–4 chỉ báo cầu D_{s,j} và hàng hóa đầu vào m, kèm dấu kỳ vọng, cho các ngành sản xuất (thép, phân bón, hóa chất, thực phẩm và đồ uống, dệt may, thủy sản, nhựa, xi măng và vật liệu, điện). Ghi vào `docs/IO_MAP_v5.md`. Đây là đăng ký trước; Thịnh duyệt rồi mới được nhìn lợi suất.

Ngành tài chính và bất động sản: để ngoài khối D ở v5, ghi đề xuất khuôn riêng (NIM, tín dụng, thanh khoản, doanh số bán) cho sau.

DỪNG. Ghi `docs/QUESTIONS_v5.md` các quyết định cần Thịnh: nguồn nào dùng, bảng ánh xạ, tiêu chí cổng tầng 1. Báo cáo ngắn rồi chờ.

## Giai đoạn 4. Tầng 1: dự báo kết quả kinh doanh (khi Thịnh cho làm tiếp)
Dựng biến đúng thời điểm (chỉ dùng số đã công bố trước ngày dự báo t). Ước lượng trên các quý có known_date ≤ 2022-12-31 theo Spec D1–D5. So với số thật của BCTC từng quý.

Đánh giá theo ngành và gộp:
- tương quan hạng của ĝ^R và của ΔGM dự báo với số thật;
- tỷ lệ đoán đúng chiều thay đổi biên gộp;
- sai số tuyệt đối trung vị của Ê so với mốc "cùng quý năm trước".

Cổng (Thịnh có thể sửa ở QUESTIONS_v5 trước khi chạy): tầng 1 đạt nếu gộp các ngành có
- tương quan hạng của ΔGM dự báo với ΔGM thật ≥ 0,15 (t ≥ 2, phân cụm theo quý), và
- tỷ lệ đúng chiều ΔGM ≥ 55%;
- và ít nhất một nửa số ngành đạt dấu dương.

Output: `results/v5/tier1_*.csv`, `docs/TIER1_v5.md` (diễn giải theo ngành: chi phí giảm có làm biên tăng không, π_s bao nhiêu, ngành nào chuyển chi phí sang giá bán).

DỪNG báo kết quả. Chỉ sang giai đoạn 5 khi Thịnh cho phép.

## Giai đoạn 5. Tầng 2 và cải thiện mô hình (khi Thịnh cho làm tiếp)
1. Thêm các hạng mục khối D vào phương trình khối C (Spec D6). Học bằng cùng bộ lọc Kalman, power prior δ = 0,25, nửa đời 3 năm, chuỗi lệch pha như hiện tại. Dùng dự báo ROE của tầng 1 làm ứng viên thay ROÊ_1 trong ICC. Chỉ giữ nếu sai số ROE thấp hơn baseline ở ít nhất 2 trong 3 năm 2020–2022 (cùng quy tắc v3).
2. So sánh tầng lồng nhau trên 2020–2022: struct gốc; + khối D; + khối D thay ROÊ. Báo IC, Q5−Q1 sau phí, hệ số η kèm dải 90%, theo tầm và theo ngành.
3. Nghiên cứu sự kiện: CAR [−20, −1] và [0, +20] phiên quanh ngày công bố của nhóm ŜUE^D cao trừ thấp.
4. Các biến thể đã bàn, mỗi biến thể tính một lần thử:
   - (a) y trừ trung bình ngành, winsorize 1%/99% theo kỳ trong hồi quy chéo;
   - (b) khoảng 80% và P(vượt) từ độ biến động riêng của mã (GARCH(1,1) hoặc độ lệch chuẩn 60 phiên) và phần dư chuẩn hóa; tiêu chí: tỷ lệ phủ gần 80%, Brier thấp hơn;
   - (c) hiệu chỉnh hiển thị bằng b_within;
   - (d) tổ hợp fm-0.9 và struct (có khối D), trọng số Bayes theo IC quá khứ;
   - (e) giảm số lần đổi mã: dải giữ hạng rộng hơn.

   Không thử thêm biến thể ngoài danh sách này mà không ghi QUESTIONS.

Output: `results/v5/compare_v5.csv`, `docs/VALIDATION_v5.md`, đề xuất `final_config` (CHƯA commit).

## Giai đoạn 6. Trang ngành, trang mã với khối D và công bố (khi Thịnh cho làm tiếp)
- Trang ngành:
  - chỉ số chi phí đầu vào của ngành so với biên gộp ngành theo thời gian;
  - chỉ báo cầu;
  - π_s và φ_s kèm dải;
  - mô hình dự báo ngành này tốt hay kém (từ giai đoạn 1, 4, 5).
- Trang mã:
  - cơ cấu chi phí σ_{i,m};
  - cú sốc chi phí và cầu của quý chưa báo cáo;
  - ĝ^R, ΔGM dự báo;
  - đóng góp từng khối của μ̂ (thác nước);
  - lịch sử dự báo tầng 1 so với thực tế.
- Phần (2) trang chính thêm thẻ "Khối đầu vào–đầu ra" và kết quả so sánh tầng lồng nhau.

`vnq publish` ghi mọi JSON mới. Chụp ảnh, test, rồi chờ lệnh push của Thịnh.

# Spec đã chốt

Ký hiệu: i mã, s ngành ICB cấp 2, q quý vừa kết thúc chưa báo cáo tại t, m hàng hóa đầu vào, j chỉ báo cầu.

- D1. Cú sốc chi phí: Δc_{i,q} = Σ_m σ_{i,m} Δln p_{m,q}. σ lấy từ thuyết minh chi phí theo yếu tố của BCTC năm gần nhất đã công bố. Phần nguyên vật liệu phân cho hàng hóa theo `IO_MAP_v5.md`. Thiếu thì dùng trung vị ngành và bật biến thiếu.
- D2. Biên gộp: ΔGM_{i,q} = −(1−π_s)·(COGS_i/Rev_i)·Δc_{i,q} + ρ_m ΔGM_{i,q−4} + v.
- D3. Doanh thu: g^R_{i,q} = α_s + Σ_j φ_{s,j} Δln D_{s,j,q} + ψ_s Δln p^out_{s,q} + ρ_g g^R_{i,q−4} + u. Mỗi ngành 2–4 chỉ báo theo bảng đăng ký trước.
- D4. Tài chính: ΔInt_{i,q} = L_i Δr^L_q; ΔFX_{i,q} = X_i Δln e_q.
- D5. Lợi nhuận và bất ngờ:
  - Ê_{i,q} = Rev_{i,q−4}(1+ĝ^R)(GM_{i,q−4}+ΔGM̂) − SGA_{i,q−4} − Int̂ + FX̂;
  - ŜUE^D = (Ê_{i,q} − E_{i,q−4}) / sd_i(E_q − E_{q−4}), sd trên 8 quý gần nhất;
  - tách ŜUE^R (chỉ thay đổi doanh thu) và ŜUE^C (chỉ thay đổi biên gộp và chi phí tài chính);
  - mốc phụ: kế hoạch lợi nhuận năm tại đại hội cổ đông nếu giai đoạn 3 cho thấy khả thi;
  - ước lượng: π_s ~ N(π, τ_π²), π ~ N(0,5; 0,25²), τ_π ~ Half-Normal(0,2); φ_{s,j} có prior N(dấu_kỳ_vọng·0,5; 0,5²); Gibbs/Metropolis như `vnq/model/value.py`.
- D6. Phương trình lợi suất (khối C mở rộng), z là thứ hạng chéo về [−0,5; 0,5]:
  y_{i,t} = a + κ z^icc + d miss + β z^B + η_R z(ŜUE^R) + η_C z(ŜUE^C) + η_A z(SUE^act) + e
  - trước ngày công bố quý q dùng ŜUE; từ ngày công bố dùng SUE^act;
  - SUE^act = (E_{i,q} − E_{i,q−4}) / sd_i;
  - prior η ~ N(0, phương sai prior của β).
- Hiển thị:
  - μ̂ đã hiệu chỉnh = b_within·μ̂;
  - tỷ lệ vượt thực tế theo nhóm hạng từ đoạn kiểm định;
  - số kỳ độc lập = số kỳ không chồng lấn;
  - bootstrap khối: 2.000 lần, khối dài H phiên.

# Dừng lại và hỏi (ghi `docs/QUESTIONS_v5.md`, chọn phương án an toàn) khi
- Không có thuyết minh chi phí theo yếu tố trong dữ liệu Vietcap: đề xuất nguồn thay thế, không tự cào web khi chưa rõ điều khoản.
- Một nguồn ngoài không có ngày công bố để dựng đúng thời điểm.
- Độ phủ của khối D dưới 50% số mã trong các ngành đăng ký.
- Bất kỳ việc nào cần mở holdout, push, đổi chân trang pháp lý, công bố giá.
- Kết quả giai đoạn 1 mâu thuẫn mạnh với số trong Bối cảnh (lệch quá 0,01 ở IC hoặc quá 0,5 ở t).
- Số lần thử vượt 100 tính cả 76 lần cũ.

# Kiểm tra cuối mỗi giai đoạn 1, 2, 4, 5, 6 (bắt buộc)
Gọi subagent `reviewer` với brief:

"Bạn không viết code này. Đọc docs/PLAN_v5.md (giai đoạn N) và các file vừa đổi. Kiểm tra:
(1) mọi phép tính chỉ dùng thông tin đã công bố trước ngày dự báo (known_date, ngày công bố số liệu vĩ mô), không chạm kỳ có end_date ≥ 2023-01-01;
(2) công thức khớp Spec D1–D6 và các định nghĩa hiển thị;
(3) số trong docs và trên trang khớp file trong results/ và site/data/;
(4) số lần thử được ghi đủ vào experiments.jsonl;
(5) dấu và độ lớn hệ số hợp lý về kinh tế;
(6) trang: song ngữ, không giá, không từ cấm, 375 px đọc được, bàn phím dùng được, mỗi JS < 40 KB, reduced-motion tắt chuyển động.
Liệt kê vấn đề theo mức nghiêm trọng, kèm file:line và cách sửa."

Sửa các vấn đề nghiêm trọng rồi mới báo xong giai đoạn. Chỉ đưa reviewer đúng các file cần đối chiếu.

# Báo cáo khi xong mỗi lần dừng
Ngắn, trong `docs/REPORT_v5.md`:
- đã làm gì;
- phát hiện chính bằng lời thường;
- file nào;
- câu hỏi cần Thịnh quyết;
- kết quả review.

# Phụ lục: reviewer
Nếu chưa có `~/.claude/agents/reviewer.md`, tạo:
---
name: reviewer
description: Independent check of econometric and code logic after implementation - sample construction, identification assumptions, clustering, sign and magnitude sanity.
tools: Read, Grep, Glob, Bash
model: opus
---
You did not write this code. Check it against the stated design. List problems ranked by severity with file:line and a concrete fix. Do not edit files.
