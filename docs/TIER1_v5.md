# Tầng 1 khối D (giai đoạn 4, v5): kết quả

Ngày chốt: 15/12/2026. Mã: `vnq/v5/tier1.py`. Kết quả: `results/v5/tier1_gate.json`, `results/v5/tier1_panel.csv`; bản cho trang: `data/stocks/tier1.json` (atlas-export).

## Câu hỏi
Biết giá hàng hóa đầu vào (World Bank Pink Sheet) và tỷ giá (World Bank GEM) đến quý q, có dự báo được chiều thay đổi biên lợi nhuận gộp (ΔGM) của doanh nghiệp sản xuất ở quý q trước khi báo cáo ra không?

## Cách làm
- Cú sốc chi phí: Δc = σ · Σ w · Δln P^VND ở quý q − trễ (σ là tỷ trọng nguyên vật liệu trong giá vốn, báo cáo năm gần nhất đã công bố; thiếu thì trung vị nhóm, có đánh dấu).
- ΔGM = b_s · Δc + ρ · ΔGM_{q−4}, b_s = 1 − π_s (Gibbs, tiên nghiệm theo IO_MAP bản chốt). Phương trình doanh thu D3: Bayesian ridge.
- Cửa sổ mở rộng; chỉ dùng số liệu đã biết ở thời điểm dự báo. Cửa sổ đánh giá 2019Q1–2022Q3 (15 quý; quý 2022Q4 không có vì cần báo cáo đến 2023, holdout). 59 doanh nghiệp được đánh giá (61 trong bảng, gồm quý 2022Q4 không đánh giá), 9 ngành.

## Cổng (PREREG_v5, quyết định Q13)
| Điều kiện | Kết quả | Đạt |
|---|---|---|
| Tương quan hạng ΔGM trung bình ≥ 0,15 và t ≥ 2 (14 bậc tự do) | 0,209; t = 5,04; 90%: 0,136–0,283 | Có |
| Tỷ lệ đúng chiều ≥ 0,55 và cận dưới 90% > 0,5 | 0,507; 90%: 0,464–0,549 | Không |
| Ít nhất nửa số ngành có tương quan dương | 7/9 | Có |

**Cổng không đạt.** Không làm giai đoạn 5 (tầng 2). Khối D không đi vào xếp hạng; trên trang mọi kết quả khối D ghi "thăm dò".

## Theo ngành (nói thường)
| Ngành | Số mã | Tương quan hạng | Đúng chiều | π (90%) |
|---|---|---|---|---|
| Xi măng | 8 | 0,08 | 53% | 0,99 (0,92–1,05) |
| Hóa chất | 4 | −0,04 | 64% | 1,09 (0,98–1,20) |
| Phân bón | 3 | −0,10 | 43% | 1,22 (1,10–1,35) |
| Thủy sản | 7 | 0,21 | 51% | 1,00 (0,83–1,17) |
| Thực phẩm | 9 | 0,16 | 44% | 0,88 (0,63–1,07) |
| Nhựa | 6 | 0,20 | 70% | 0,98 (0,92–1,03) |
| Điện | 12 | 0,34 | 45% | 0,97 (0,94–1,01) |
| Thép | 4 | 0,26 | 50% | 1,06 (0,95–1,18) |
| Dệt may | 6 | 0,19 | 47% | 1,08 (0,92–1,26) |

- Tương quan hạng đạt cổng, nhưng phần lớn đến từ ΔGM_{q−4} (biên lợi nhuận quay về mức cũ): riêng −ΔGM_{q−4} cho tương quan theo quý 0,26 (t 7,1, 11 quý); riêng cú sốc chi phí (x ≠ 0) chỉ 0,06 (t 1,4; 90%: −0,02 đến 0,14). Trong 2019–2022, cú sốc chi phí đo được tự nó chưa xếp hạng ΔGM tốt hơn ngẫu nhiên.
- Tỷ lệ đúng chiều 51% tính 64/777 dự báo bằng 0 (nhóm không có giá đầu vào, hoặc thiếu x hay ΔGM_{q−4}) là trượt. PREREG không nói cách tính số 0. Bỏ các dự báo bằng 0: 55,0%, cận dưới 90% 0,517 (đạt điều kiện này); tính nửa đúng: 54,7% (không đạt). Giữ kết luận "không đạt" vì đổi quy ước sau khi thấy kết quả là chọn sau. Ghi trong QUESTIONS_v6.
- π gần 1 ở hầu hết ngành nghĩa là biên lợi nhuận gộp hầu như không đổi theo cú sốc chi phí đo được. π là hệ số dạng rút gọn, ước lượng trong mẫu đến 2022, không phải mức chuyển chi phí đã xác định: π > 1 (phân bón cả dải, hóa chất, thép) phù hợp với giá đầu ra (urê, DAP, thép) đi cùng giá đầu vào, mà phương trình D2 không có.
- Tương quan theo ngành tính sau khi trừ trung vị theo quý (không đăng ký trước); tương quan thô khác nhiều (điện 0,34 so với 0,11 thô) nhưng thô vẫn dương ở cả 9 ngành.
- So với dự báo ngây thơ (ΔGM bằng 0), sai số tuyệt đối của mô hình nhỏ hơn chỉ ở phân bón, thủy sản, thực phẩm và thép.
- Mỗi ngành có 3–12 mã: kết quả từng ngành nhiễu.

## Mã bị loại (IO_MAP bản chốt)
TLH, SMC, TVN (phân phối thép); TIS (lò cao chưa xác minh trong báo cáo thường niên); POM (phôi mua ngoài chưa xác minh); VNM, MCM (sữa: không có giá đầu vào); MSN, PAN, REE (tập đoàn đa ngành); MCH, MML (công ty con Masan); LAS, BFC, SFG (NPK: không có đầu vào trong bản đồ).

## Sai lệch so với đăng ký trước (reviewer giai đoạn 4, 15/12/2026)
- Cửa sổ: Q10/PREREG ghi 2019Q2–2022Q4; mã đánh giá 2019Q1–2022Q3 (2022Q4 cần báo cáo năm 2023, holdout). Quý 2019Q1 chỉ dùng tiên nghiệm (chưa có dữ liệu huấn luyện); bỏ 2019Q1 không đổi kết luận (ρ 0,195, t 4,65; đúng chiều 50,8%, cận dưới 0,462).
- ΔGM_{q−4} thiếu ở cả bốn quý 2019 (dữ liệu quý theo thời điểm bắt đầu 2018), nên 2019 kiểm định một mô hình chỉ có chi phí.
- IO_MAP mục 8 (dấu nhiên liệu bằng 0 cho điện than, điện khí) chưa được áp dụng trong mã: trường `sign` không được đọc. Ảnh hưởng nhỏ (π điện 0,97). Chạy lại sẽ là một lần thử mới, nên không chạy.
- t của tỷ lệ đúng chiều trong tier1_gate.json trước đây so với 0; đã sửa thành so với 0,5 (t 0,29).

## Giới hạn thêm
- σ lấy báo cáo năm có ngày công bố muộn nhất, không phải năm tài chính mới nhất; số liệu là bản hiện hành (có thể đã điều chỉnh) dù ngày là ngày công bố đầu tiên.
- Tỷ giá GEM công bố trễ khoảng ba tháng; trang dùng quý gần nhất có đủ số liệu cho cú sốc chi phí hiện tại (ghi quý trên trang). Giá lúa mạch (bia) dừng từ 2020, nên nhóm bia không có cú sốc hiện tại.
- results/v5/tier1_panel.csv và tier1_pred.csv có kết quả 2022Q4 (báo cáo năm 2023); không dùng để huấn luyện, đánh giá hay xuất ra trang.
