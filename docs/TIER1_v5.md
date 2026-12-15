# Tầng 1 khối D (giai đoạn 4, v5): kết quả

Ngày chốt: 15/12/2026. Mã: `vnq/v5/tier1.py`. Kết quả: `results/v5/tier1_gate.json`, `results/v5/tier1_panel.csv`; bản cho trang: `data/stocks/tier1.json` (atlas-export).

## Câu hỏi
Biết giá hàng hóa đầu vào (World Bank Pink Sheet) và tỷ giá (World Bank GEM) đến quý q, có dự báo được chiều thay đổi biên lợi nhuận gộp (ΔGM) của doanh nghiệp sản xuất ở quý q trước khi báo cáo ra không?

## Cách làm
- Cú sốc chi phí: Δc = σ · Σ w · Δln P^VND ở quý q − trễ (σ là tỷ trọng nguyên vật liệu trong giá vốn, báo cáo năm gần nhất đã công bố; thiếu thì trung vị nhóm, có đánh dấu).
- ΔGM = b_s · Δc + ρ · ΔGM_{q−4}, b_s = 1 − π_s (Gibbs, tiên nghiệm theo IO_MAP bản chốt). Phương trình doanh thu D3: Bayesian ridge.
- Cửa sổ mở rộng; chỉ dùng số liệu đã biết ở thời điểm dự báo. Cửa sổ đánh giá 2019Q1–2022Q3 (15 quý; quý 2022Q4 không có vì cần báo cáo đến 2023, holdout). 61 doanh nghiệp, 9 ngành.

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
| Xi măng | 8 | 0,08 | 53% | 0,99 (0,93–1,05) |
| Hóa chất | 4 | −0,04 | 64% | 1,09 (0,99–1,20) |
| Phân bón | 3 | −0,11 | 43% | 1,22 (1,10–1,35) |
| Thủy sản | 7 | 0,21 | 51% | 1,00 (0,83–1,17) |
| Thực phẩm | 9 | 0,16 | 44% | 0,88 (0,63–1,07) |
| Nhựa | 6 | 0,20 | 70% | 0,98 (0,92–1,03) |
| Điện | 12 | 0,34 | 45% | 0,97 (0,94–1,01) |
| Thép | 4 | 0,26 | 50% | 1,06 (0,95–1,18) |
| Dệt may | 6 | 0,19 | 47% | 1,08 (0,92–1,26) |

- Mô hình xếp thứ tự các doanh nghiệp theo mức đổi biên lợi nhuận khá phù hợp (tương quan dương ở 7/9 ngành, mạnh nhất ở điện, thép, thủy sản), nhưng đoán đúng chiều tăng hay giảm chỉ như tung đồng xu (51%).
- π gần 1 ở hầu hết ngành: phù hợp với việc doanh nghiệp chuyển gần hết chi phí sang giá bán, nên cú sốc chi phí ít còn lại trong biên lợi nhuận. Đây là lý do có thể khiến tỷ lệ đúng chiều thấp.
- So với dự báo ngây thơ (ΔGM bằng 0), sai số tuyệt đối của mô hình nhỏ hơn chỉ ở phân bón, thủy sản, thực phẩm và thép.
- Mỗi ngành có 3–12 mã: kết quả từng ngành nhiễu.

## Mã bị loại (IO_MAP bản chốt)
TLH, SMC, TVN (phân phối thép); TIS (lò cao chưa xác minh trong báo cáo thường niên); POM (phôi mua ngoài chưa xác minh); VNM, MCM (sữa: không có giá đầu vào); MSN, PAN, REE (tập đoàn đa ngành); MCH, MML (công ty con Masan); LAS, BFC, SFG (NPK: không có đầu vào trong bản đồ).
